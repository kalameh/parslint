"""Unit tests for parslint."""

import json
import tempfile
import unittest
from pathlib import Path

from parslint.config import LintConfig
from parslint.engine import lint_file, lint_text


class TestParsLint(unittest.TestCase):
    def test_markdown_preserves_code_and_urls(self) -> None:
        md = (
            "---\n"
            "title: مي خواهم تست كنم\n"
            "---\n"
            "من مي خواهم كتاب ها را بخوانم و [لينك ها را](https://example.com/مي-خواهم) ببينم.\n"
            "این یک کد اینلاین است: `مي خواهم كتاب ها`\n"
            "```python\n"
            "x = 'مي خواهم كتاب ها'\n"
            "```\n"
        )
        res = lint_text(md, file_type=".md")
        self.assertIn("title: مي خواهم تست كنم", res.fixed_content)  # frontmatter untouched
        self.assertIn("من می‌خواهم کتاب‌ها را بخوانم", res.fixed_content)
        self.assertIn("[لینک‌ها را](https://example.com/مي-خواهم)", res.fixed_content)  # label fixed, URL intact
        self.assertIn("`مي خواهم كتاب ها`", res.fixed_content)  # inline code intact
        self.assertIn("x = 'مي خواهم كتاب ها'", res.fixed_content)  # fenced code intact

    def test_json_i18n_preserves_keys_and_placeholders(self) -> None:
        raw = json.dumps(
            {
                "welcome_msg": "سلام {{user_name}} , كتاب هاي جديد آماده است?",
                "nested": {"btn": "مي خواهم ادامه دهم"},
            },
            ensure_ascii=False,
        )
        res = lint_text(raw, file_type=".json")
        parsed = json.loads(res.fixed_content)
        self.assertEqual(parsed["welcome_msg"], "سلام {{user_name}}، کتاب‌های جدید آماده است؟")
        self.assertEqual(parsed["nested"]["btn"], "می‌خواهم ادامه دهم")

    def test_code_comments_only(self) -> None:
        code = (
            "msg = 'مي خواهم كتاب ها'  # اين يك كامنت مي باشد\n"
            "print(msg)\n"
        )
        res = lint_text(code, file_type=".py")
        self.assertIn("msg = 'مي خواهم كتاب ها'", res.fixed_content)  # code untouched
        self.assertIn("# این یک کامنت می‌باشد", res.fixed_content)  # comment fixed

    def test_file_fix_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "doc.md"
            p.write_text("خانه ام بسيار زيباترين است و مي روم .\n", encoding="utf-8")
            res = lint_file(p, write_fix=True)
            self.assertTrue(res.changed)
            self.assertEqual(p.read_text(encoding="utf-8"), "خانه‌ام بسیار زیباترین است و می‌روم.\n")

    def test_optional_persian_digits(self) -> None:
        cfg = LintConfig(convert_digits_to_persian=True)
        res = lint_text("تعداد 12 کتاب در سال 1404 منتشر شد.\n", file_type=".txt", config=cfg)
        self.assertEqual(res.fixed_content, "تعداد ۱۲ کتاب در سال ۱۴۰۴ منتشر شد.\n")


if __name__ == "__main__":
    unittest.main()
