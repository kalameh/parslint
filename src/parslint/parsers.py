"""Structure-aware (AST-like) parsers for Markdown, JSON i18n, and code comments."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Callable, Tuple

from .rules import RuleMatch

INLINE_CODE_OR_LINK_RE = re.compile(
    r"(`+[^`]*`+|!?\[([^\]]*)\]\(([^)]+)\)|<[^>]+>)"
)
FENCE_RE = re.compile(r"^\s*(```+|~~~+)")
def _split_comment(line: str, marker: str) -> Tuple[str, str] | None:
    """Split a line into (code_plus_marker, comment_text) while ignoring markers inside quotes."""
    in_quote: str | None = None
    escaped = False
    i = 0
    mlen = len(marker)
    while i < len(line):
        ch = line[i]
        if escaped:
            escaped = False
            i += 1
            continue
        if ch == "\\":
            escaped = True
            i += 1
            continue
        if in_quote:
            if ch == in_quote:
                in_quote = None
            i += 1
            continue
        if ch in ('"', "'"):
            in_quote = ch
            i += 1
            continue
        if line[i : i + mlen] == marker:
            j = i + mlen
            while j < len(line) and line[j] in (" ", "\t"):
                j += 1
            return line[:j], line[j:]
        i += 1
    return None


@dataclass
class ParseIssue:
    line: int
    rule_id: str
    message: str
    context: str


def process_markdown(
    content: str,
    transform: Callable[[str], Tuple[str, list[RuleMatch]]],
) -> Tuple[str, list[ParseIssue]]:
    """Lint Markdown while skipping frontmatter, fenced code, inline code, HTML tags, and link URLs."""
    lines = content.splitlines(keepends=True)
    out_lines: list[str] = []
    issues: list[ParseIssue] = []

    in_fence = False
    fence_marker = ""
    in_frontmatter = False

    for line_no, raw_line in enumerate(lines, start=1):
        stripped = raw_line.strip()

        # YAML frontmatter handling at top of file
        if line_no == 1 and stripped == "---":
            in_frontmatter = True
            out_lines.append(raw_line)
            continue
        if in_frontmatter:
            out_lines.append(raw_line)
            if stripped == "---":
                in_frontmatter = False
            continue

        # Fenced code block handling
        fence_match = FENCE_RE.match(raw_line)
        if fence_match:
            marker = fence_match.group(1)[0]
            if not in_fence:
                in_fence = True
                fence_marker = marker
            elif marker == fence_marker:
                in_fence = False
                fence_marker = ""
            out_lines.append(raw_line)
            continue

        if in_fence:
            out_lines.append(raw_line)
            continue

        # Process prose outside inline code, HTML tags, and link URLs
        new_line, line_matches = _process_markdown_line(raw_line, transform)
        out_lines.append(new_line)
        for m in line_matches:
            issues.append(ParseIssue(line=line_no, rule_id=m.rule_id, message=m.message, context=raw_line.strip()[:80]))

    return "".join(out_lines), issues


def _process_markdown_line(
    line: str,
    transform: Callable[[str], Tuple[str, list[RuleMatch]]],
) -> Tuple[str, list[RuleMatch]]:
    result: list[str] = []
    matches: list[RuleMatch] = []
    pos = 0

    for m in INLINE_CODE_OR_LINK_RE.finditer(line):
        start, end = m.span()
        if start > pos:
            fixed, seg_matches = transform(line[pos:start])
            result.append(fixed)
            matches.extend(seg_matches)

        token = m.group(0)
        # If it is a Markdown link/image [label](url), lint ONLY the label!
        if token.startswith("[") or token.startswith("!["):
            prefix = "![" if token.startswith("![") else "["
            label = m.group(2)
            url = m.group(3)
            fixed_label, lbl_matches = transform(label)
            matches.extend(lbl_matches)
            result.append(f"{prefix}{fixed_label}]({url})")
        else:
            # Inline code or HTML tag: leave untouched
            result.append(token)
        pos = end

    if pos < len(line):
        fixed, seg_matches = transform(line[pos:])
        result.append(fixed)
        matches.extend(seg_matches)

    return "".join(result), matches


def process_json(
    content: str,
    transform: Callable[[str], Tuple[str, list[RuleMatch]]],
) -> Tuple[str, list[ParseIssue]]:
    """Lint JSON i18n string values while preserving keys and structure."""
    data = json.loads(content)
    issues: list[ParseIssue] = []

    def walk(node: Any, key_path: str) -> Any:
        if isinstance(node, dict):
            return {k: walk(v, f"{key_path}.{k}" if key_path else str(k)) for k, v in node.items()}
        if isinstance(node, list):
            return [walk(item, f"{key_path}[{i}]") for i, item in enumerate(node)]
        if isinstance(node, str):
            fixed, matches = transform(node)
            for m in matches:
                issues.append(ParseIssue(line=1, rule_id=m.rule_id, message=m.message, context=f"{key_path}: {node[:60]}"))
            return fixed
        return node

    fixed_data = walk(data, "")
    formatted = json.dumps(fixed_data, ensure_ascii=False, indent=2) + "\n"
    return formatted, issues


def process_code_comments(
    content: str,
    extension: str,
    transform: Callable[[str], Tuple[str, list[RuleMatch]]],
) -> Tuple[str, list[ParseIssue]]:
    """Lint single-line comments in Python/JS/TS/Go source files without touching executable code."""
    marker = "#" if extension in {".py", ".sh", ".yaml", ".yml"} else "//"
    lines = content.splitlines(keepends=True)
    out_lines: list[str] = []
    issues: list[ParseIssue] = []

    for line_no, raw_line in enumerate(lines, start=1):
        ending = "\n" if raw_line.endswith("\n") else ""
        body = raw_line[:-1] if ending else raw_line
        split = _split_comment(body, marker)
        if split is None:
            out_lines.append(raw_line)
            continue

        prefix, comment_text = split
        fixed_comment, matches = transform(comment_text)
        out_lines.append(f"{prefix}{fixed_comment}{ending}")
        for rule_m in matches:
            issues.append(ParseIssue(line=line_no, rule_id=rule_m.rule_id, message=rule_m.message, context=comment_text.strip()[:80]))

    return "".join(out_lines), issues
