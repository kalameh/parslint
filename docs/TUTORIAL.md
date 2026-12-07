# ParsLint Tutorial

> فارسی: [TUTORIAL.fa.md](TUTORIAL.fa.md)

A step-by-step guide from installation to CI integration.

## 1. Install

You need Python 3.9 or newer. Clone the repository and install the package in editable mode:

```bash
git clone https://github.com/<your-username>/parslint.git
cd parslint
pip install -e .
```

Verify the installation:

```bash
parslint --help
```

## 2. First run: check mode

Point `check` at any file or directory. Directories are scanned recursively for supported files: Markdown (`.md`, `.mdx`, `.markdown`), JSON (`.json`), and source files (`.py`, `.js`, `.ts`, `.tsx`, `.jsx`, `.go`, `.rs`, `.java`, `.sh`, `.yaml`, `.yml`) — in source files, only comments are linted.

```bash
parslint check docs/ locales/fa.json
```

Each finding is reported with its file, position, and rule code (`FA001`–`FA006`). The exit code is non-zero when findings exist, which makes `check` suitable for scripts and CI.

## 3. Read the output in other formats

```bash
# Machine-readable report
parslint check docs/ --format json

# Inline annotations inside GitHub Actions logs
parslint check docs/ --format github
```

## 4. Fix mode

```bash
parslint fix docs/ locales/
```

`fix` rewrites files in place. Two things to know before you run it on a real project:

- Always run it on a clean git working tree (or commit first) so you can review everything with `git diff`.
- JSON files are re-serialized with 2-space indentation as a whole file, not patched string-by-string. If your project formats JSON differently, expect a larger diff the first time.

## 5. Configuration: `.parslint.json`

By default ParsLint reads `.parslint.json` from the current directory (override with `--config path/to/file.json`). Every rule can be toggled, and you can add ignore patterns:

```json
{
  "fix_arabic_chars": true,
  "fix_zwnj_prefix": true,
  "fix_zwnj_suffix": true,
  "fix_punctuation": true,
  "fix_extra_spaces": true,
  "convert_digits_to_persian": false,
  "ignore_patterns": [".git", "node_modules", "vendor"]
}
```

Unknown keys in the config file are ignored, so a shared config is safe across versions.

## 6. GitHub Actions

The repository ships a composite action in `action.yml`. Use it in your own workflow like this:

```yaml
name: Persian docs lint
on: [push, pull_request]
jobs:
  parslint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: <your-username>/parslint@main
        with:
          path: "docs locales"
          mode: "check"
```

## 7. Common problems

- **`parslint: command not found`** — the package is not installed, or your Python scripts directory is not on `PATH`. Activate the virtual environment you installed into (if any) and re-run `pip install -e .` inside the repository.
- **A code block or link was "fixed"** — this should not happen for fenced code blocks and URLs in Markdown; if it does, please open an issue with a minimal example. Inline code in backticks inside a sentence is treated as text in some positions; wrap real code in fenced blocks.
- **Huge JSON diff after `fix`** — expected on the first run (whole-file re-serialization, see step 4). Commit that reformat separately from content fixes.
- **Digits were converted unexpectedly** — rule `FA006` is off by default; check that your `.parslint.json` does not set `convert_digits_to_persian` to `true`.
