"""Core Persian orthography normalization and linting rules."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Tuple

from .config import LintConfig

ZWNJ = "\u200c"
PERSIAN_LETTERS = r"\u0621-\u0628\u062a-\u063a\u0641-\u0642\u0644-\u0648\u067e\u0686\u0698\u06a9\u06af\u06cc\u064a\u0643"
HAS_PERSIAN_RE = re.compile(f"[{PERSIAN_LETTERS}]")

# Protect URLs, emails, and template placeholders like {{name}}, {0}, %s, ${var}
PROTECTED_SPAN_RE = re.compile(
    r"(https?://\S+|www\.\S+|\b[\w.+-]+@[\w-]+\.[\w.-]+\b|\{\{[^}]+\}\}|\$\{[^}]+\}|\{[\w.-]+\}|%[sdif])"
)

ARABIC_CHAR_MAP = str.maketrans({
    "\u064a": "\u06cc",  # ي -> ی
    "\u0643": "\u06a9",  # ك -> ک
    "\u0649": "\u06cc",  # ى -> ی
    "\u0629": "\u0647",  # ة -> ه
    "\u06c0": "\u0647" + ZWNJ,  # ۀ -> ه‌
})

LATIN_TO_PERSIAN_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")

# Prefix 'می ' and 'نمی ' before Persian letters
ZWNJ_PREFIX_RE = re.compile(
    rf"""(^|[\s\(\[«"'،؛:])(ن?می)[ ]+([{PERSIAN_LETTERS}]{{2,}})"""
)

# Common Persian suffixes requiring ZWNJ
ZWNJ_SUFFIX_RE = re.compile(
    rf"""([{PERSIAN_LETTERS}])[ ]+(ها(?:ی|یی|یم|یت|یش|یمان|یتان|یشان)?|تر(?:ین|ی)?)(?=$|[\s،؛؟!.\)\]»"':])"""
)

# Heh + am/i/ast/im/id/and (e.g. 'خانه ام' -> 'خانه‌ام')
HEH_SUFFIX_RE = re.compile(
    r"""(ه)[ ]+(ام|ای|است|ایم|اید|اند)(?=$|[\s،؛؟!.\)\]»"':])"""
)

# Punctuation spacing and Arabic/English punctuation inside Persian text
SPACE_BEFORE_PUNCT_RE = re.compile(r"[ ]+([،؛؟!.])")
NO_SPACE_AFTER_PUNCT_RE = re.compile(rf"([،؛؟!])([{PERSIAN_LETTERS}A-Za-z])")
EN_COMMA_IN_FA_RE = re.compile(rf"(^|[{PERSIAN_LETTERS}])[ ]*,[ ]*([{PERSIAN_LETTERS}])")
EN_QMARK_IN_FA_RE = re.compile(rf"([{PERSIAN_LETTERS}])[ ]*\?")
MULTI_SPACE_RE = re.compile(r"(?<=\S)[ ]{2,}(?=\S)")
PERSIAN_DIGIT_CONTEXT_RE = re.compile(rf"(?<=[{PERSIAN_LETTERS}\s])(\d+)(?=[\s،؛؟!.{PERSIAN_LETTERS}]|$)")


@dataclass(frozen=True)
class RuleMatch:
    rule_id: str
    message: str


def contains_persian(text: str) -> bool:
    return bool(HAS_PERSIAN_RE.search(text))


def _apply_to_segment(segment: str, config: LintConfig) -> Tuple[str, list[RuleMatch]]:
    """Apply enabled rules to a plain text segment (no protected tokens)."""
    if not contains_persian(segment):
        return segment, []

    matches: list[RuleMatch] = []
    current = segment

    if config.fix_arabic_chars:
        updated = current.translate(ARABIC_CHAR_MAP)
        if updated != current:
            matches.append(RuleMatch("FA001", "کاراکترهای عربی (ي/ك/ة) به معادل استاندارد فارسی تبدیل شوند"))
            current = updated

    if config.fix_zwnj_prefix:
        updated = ZWNJ_PREFIX_RE.sub(rf"\1\2{ZWNJ}\3", current)
        if updated != current:
            matches.append(RuleMatch("FA002", "فاصله پس از پیشوند «می/نمی» باید نیم‌فاصله باشد"))
            current = updated

    if config.fix_zwnj_suffix:
        updated = ZWNJ_SUFFIX_RE.sub(rf"\1{ZWNJ}\2", current)
        updated = HEH_SUFFIX_RE.sub(rf"\1{ZWNJ}\2", updated)
        if updated != current:
            matches.append(RuleMatch("FA003", "پسوندهای جمع/تفضیلی (ها/تر/ترین) و شناسه‌های پس از «ه» نیاز به نیم‌فاصله دارند"))
            current = updated

    if config.fix_punctuation:
        updated = EN_COMMA_IN_FA_RE.sub(r"\1، \2", current)
        updated = EN_QMARK_IN_FA_RE.sub(r"\1؟", updated)
        updated = SPACE_BEFORE_PUNCT_RE.sub(r"\1", updated)
        updated = NO_SPACE_AFTER_PUNCT_RE.sub(r"\1 \2", updated)
        if updated != current:
            matches.append(RuleMatch("FA004", "فاصله‌گذاری یا نوع علائم نگارشی فارسی اصلاح شود"))
            current = updated

    if config.fix_extra_spaces:
        updated = MULTI_SPACE_RE.sub(" ", current)
        if updated != current:
            matches.append(RuleMatch("FA005", "فاصله‌های اضافی بین کلمات حذف شود"))
            current = updated

    if config.convert_digits_to_persian:
        updated = PERSIAN_DIGIT_CONTEXT_RE.sub(
            lambda m: m.group(1).translate(LATIN_TO_PERSIAN_DIGITS),
            current,
        )
        if updated != current:
            matches.append(RuleMatch("FA006", "اعداد درون متن فارسی به ارقام فارسی تبدیل شوند"))
            current = updated

    return current, matches


def apply_rules(text: str, config: LintConfig | None = None) -> Tuple[str, list[RuleMatch]]:
    """Apply Persian rules while preserving URLs, emails, and template placeholders."""
    cfg = config or LintConfig()
    if not text or not contains_persian(text):
        return text, []

    parts = PROTECTED_SPAN_RE.split(text)
    all_matches: list[RuleMatch] = []
    rebuilt: list[str] = []

    for idx, part in enumerate(parts):
        # Odd indices are protected spans captured by PROTECTED_SPAN_RE
        if idx % 2 == 1:
            rebuilt.append(part)
        else:
            fixed, matches = _apply_to_segment(part, cfg)
            rebuilt.append(fixed)
            all_matches.extend(matches)

    # Deduplicate rule IDs per segment
    seen: set[str] = set()
    unique_matches: list[RuleMatch] = []
    for m in all_matches:
        if m.rule_id not in seen:
            seen.add(m.rule_id)
            unique_matches.append(m)

    return "".join(rebuilt), unique_matches
