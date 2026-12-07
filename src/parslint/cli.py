"""Command-line interface for parslint."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import LintConfig
from .engine import iter_target_files, lint_file


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="parslint",
        description="AST-aware Persian orthography linter and auto-fixer.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    for cmd in ("check", "fix"):
        p = sub.add_parser(cmd, help=f"{cmd.capitalize()} Persian orthography in target files/directories")
        p.add_argument("paths", nargs="+", type=Path, help="Files or directories to scan")
        p.add_argument("--config", type=Path, default=Path(".parslint.json"), help="Path to config JSON")
        p.add_argument(
            "--format",
            choices=("text", "json", "github"),
            default="text",
            help="Output report format",
        )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    config = LintConfig.from_file(args.config)
    files = iter_target_files(args.paths, config)
    write_fix = args.command == "fix"

    all_issues = []
    fixed_count = 0

    for f in files:
        res = lint_file(f, config=config, write_fix=write_fix)
        if write_fix and res.changed:
            fixed_count += 1
        all_issues.extend(res.issues)

    if args.format == "json":
        payload = [
            {
                "file": i.file_path,
                "line": i.line,
                "rule": i.rule_id,
                "message": i.message,
                "context": i.context,
            }
            for i in all_issues
        ]
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    elif args.format == "github":
        for i in all_issues:
            print(f"::warning file={i.file_path},line={i.line},title={i.rule_id}::{i.message}")
    else:
        for i in all_issues:
            print(f"{i.file_path}:{i.line} [{i.rule_id}] {i.message}")
        if write_fix:
            print(f"Done. Fixed {fixed_count} file(s), resolved {len(all_issues)} issue(s).")
        elif not all_issues:
            print(f"OK. Checked {len(files)} file(s), 0 issues found.")
        else:
            print(f"Found {len(all_issues)} issue(s) across {len(files)} file(s).")

    return 1 if (args.command == "check" and all_issues) else 0


if __name__ == "__main__":
    sys.exit(main())
