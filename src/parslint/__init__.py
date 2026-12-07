"""parslint: AST-aware Persian orthography linter and auto-fixer."""

from .config import LintConfig
from .engine import LintIssue, LintResult, lint_file, lint_text
from .rules import apply_rules

__all__ = [
    "LintConfig",
    "LintIssue",
    "LintResult",
    "apply_rules",
    "lint_file",
    "lint_text",
]
__version__ = "0.1.0"
