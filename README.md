# ParsLint

> فارسی: [README.fa.md](README.fa.md)

An AST-aware linter and auto-fixer for Persian orthography in Markdown documentation, JSON i18n files, and source-code comments.

## Why ParsLint?

Traditional text tools work on raw text, so running them over technical documentation corrupts code blocks, links, template variables (`{{name}}`), or JSON keys. ParsLint understands the structure of each file format and applies Persian writing rules **only to human-readable text**.

## Features

- **Structure-aware (AST-aware):** Markdown code blocks, URLs, and placeholders are left untouched; in JSON files only string values are linted, never keys.
- **Rule set:**
  - `FA001` — Normalize Arabic letters (`ي`, `ك`, `ة`) to standard Persian (`ی`, `ک`, `ه`)
  - `FA002` — Correct ZWNJ (نیم‌فاصله) in the verbal prefixes «می‌» / «نمی‌»
  - `FA003` — Correct ZWNJ in plural and comparative suffixes and after final «ه»
  - `FA004` — Fix spacing and Persian punctuation
  - `FA005` — Remove redundant spaces
  - `FA006` — Optional conversion of digits to Persian digits (off by default)
- **Output formats:** plain text, JSON, and a GitHub Actions format (`--format github`) with inline annotations.
- **Configurable:** every rule can be toggled in a `.parslint.json` config file.
- **GitHub Action included:** lint your docs and locales in CI with the bundled `action.yml`.
- **Zero runtime dependencies.**

## Requirements

- Python 3.9 or newer

## Quick start

```bash
pip install -e .

# Check files without modifying them
parslint check docs/ locales/

# Auto-fix files in place
parslint fix docs/ locales/
```

> **Note:** in `fix` mode, JSON files are rewritten completely with standard formatting (2-space indentation), not just the strings inside them. Review the result with `git diff` before running it on a real repository.

## Running the tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE). Copyright (c) Kalameh.
