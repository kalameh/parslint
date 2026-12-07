"""Configuration loader for parslint."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class LintConfig:
    """Toggleable Persian linting rules."""

    fix_arabic_chars: bool = True
    fix_zwnj_prefix: bool = True
    fix_zwnj_suffix: bool = True
    fix_punctuation: bool = True
    fix_extra_spaces: bool = True
    convert_digits_to_persian: bool = False
    ignore_patterns: list[str] = field(
        default_factory=lambda: [
            ".git",
            "node_modules",
            "__pycache__",
            ".venv",
            "venv",
            "dist",
            "build",
        ]
    )

    @classmethod
    def from_file(cls, path: Optional[Path]) -> "LintConfig":
        if path is None or not path.exists():
            return cls()
        data = json.loads(path.read_text(encoding="utf-8"))
        valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        return cls(**filtered)
