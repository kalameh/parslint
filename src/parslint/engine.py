"""Main linting engine dispatching files to structure-aware parsers."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from .config import LintConfig
from .parsers import ParseIssue, process_code_comments, process_json, process_markdown
from .rules import apply_rules

MARKDOWN_EXTS = {".md", ".mdx", ".markdown"}
JSON_EXTS = {".json"}
CODE_EXTS = {".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java", ".sh", ".yaml", ".yml"}
TEXT_EXTS = {".txt", ".rst"}
SUPPORTED_EXTS = MARKDOWN_EXTS | JSON_EXTS | CODE_EXTS | TEXT_EXTS


@dataclass
class LintIssue:
    file_path: str
    line: int
    rule_id: str
    message: str
    context: str


@dataclass
class LintResult:
    file_path: str
    original_content: str
    fixed_content: str
    issues: list[LintIssue] = field(default_factory=list)

    @property
    def changed(self) -> bool:
        return self.original_content != self.fixed_content


def lint_text(
    content: str,
    file_type: str = ".md",
    config: LintConfig | None = None,
    file_path: str = "<stdin>",
) -> LintResult:
    cfg = config or LintConfig()
    ext = file_type.lower() if file_type.startswith(".") else f".{file_type.lower()}"
    transform = lambda s: apply_rules(s, cfg)

    raw_issues: list[ParseIssue]
    if ext in MARKDOWN_EXTS:
        fixed, raw_issues = process_markdown(content, transform)
    elif ext in JSON_EXTS:
        fixed, raw_issues = process_json(content, transform)
    elif ext in CODE_EXTS:
        fixed, raw_issues = process_code_comments(content, ext, transform)
    else:
        lines = content.splitlines(keepends=True)
        fixed_lines: list[str] = []
        raw_issues = []
        for idx, line in enumerate(lines, start=1):
            fl, matches = transform(line)
            fixed_lines.append(fl)
            for m in matches:
                raw_issues.append(ParseIssue(line=idx, rule_id=m.rule_id, message=m.message, context=line.strip()[:80]))
        fixed = "".join(fixed_lines)

    issues = [
        LintIssue(
            file_path=file_path,
            line=i.line,
            rule_id=i.rule_id,
            message=i.message,
            context=i.context,
        )
        for i in raw_issues
    ]
    return LintResult(
        file_path=file_path,
        original_content=content,
        fixed_content=fixed,
        issues=issues,
    )


def lint_file(path: Path, config: LintConfig | None = None, write_fix: bool = False) -> LintResult:
    content = path.read_text(encoding="utf-8")
    result = lint_text(content, file_type=path.suffix, config=config, file_path=str(path))
    if write_fix and result.changed:
        path.write_text(result.fixed_content, encoding="utf-8")
    return result


def iter_target_files(paths: Iterable[Path], config: LintConfig) -> list[Path]:
    found: list[Path] = []
    ignored = set(config.ignore_patterns)

    for target in paths:
        if target.is_file():
            if target.suffix.lower() in SUPPORTED_EXTS:
                found.append(target)
        elif target.is_dir():
            for p in sorted(target.rglob("*")):
                if any(part in ignored for part in p.parts):
                    continue
                if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS:
                    found.append(p)
    return found
