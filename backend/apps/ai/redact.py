"""
Redaction of personal data before text goes to a third-party model.

Covers e-mail addresses, Egyptian mobile numbers (01[0125]xxxxxxxx, +20 / 0020 / 20 forms),
other international phone numbers, the 14-digit Egyptian national ID, Egyptian IBANs (EG + 27
characters) and card-like numbers (13-19 digits that pass the Luhn check). Arabic-Indic digits
are read as ASCII digits. Each hit is replaced by a tag such as [PHONE].

shortcut: regex recognisers, not Microsoft Presidio (a new heavy dependency: spaCy models, about
500 MB; the host has no room and the wave-2 package rule allows only packages the spec names for
a task that needs them). Names and street addresses are NOT detected. Upgrade: add Presidio with
these same patterns as custom recognisers if free-text names must be removed too.
"""

from __future__ import annotations

import re

_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")

_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_IBAN = re.compile(r"\bEG\d{2}(?:[ \-]?\d){25}\b", re.IGNORECASE)
_NATIONAL_ID = re.compile(
    r"(?<![\d])[23]\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{7}(?![\d])"
)
_EG_MOBILE = re.compile(r"(?<![\d])(?:(?:\+?20|0020)[ \-]?)?0?1[0125](?:[ \-]?\d){8}(?![\d])")
_INTL_PHONE = re.compile(r"(?<![\w])\+\d{1,3}(?:[ \-]?\d){7,12}(?![\d])")
_CARD = re.compile(r"(?<![\d])(?:\d[ \-]?){13,19}(?![\d])")


def _luhn(digits: str) -> bool:
    total, flip = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if flip:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
        flip = not flip
    return total % 10 == 0


def redact(text: str) -> tuple[str, dict]:
    """Return (clean text, {tag: count}). Original digits are kept when nothing matches."""
    if not text:
        return text, {}
    out = text.translate(_DIGITS)
    counts: dict[str, int] = {}

    def sub(pattern, tag, check=None):
        nonlocal out

        def repl(m):
            if check and not check(m.group(0)):
                return m.group(0)
            counts[tag] = counts.get(tag, 0) + 1
            return f"[{tag}]"

        out = pattern.sub(repl, out)

    sub(_EMAIL, "EMAIL")
    sub(_IBAN, "IBAN")
    sub(_NATIONAL_ID, "NATIONAL_ID")
    sub(
        _CARD,
        "CARD",
        lambda s: _luhn(re.sub(r"\D", "", s)) and 13 <= len(re.sub(r"\D", "", s)) <= 19,
    )
    sub(_EG_MOBILE, "PHONE")
    sub(_INTL_PHONE, "PHONE")
    return out, counts


def redact_obj(value):
    """Redact every string in a JSON-like structure. Returns (clean value, total hits)."""
    total = 0

    def walk(v):
        nonlocal total
        if isinstance(v, str):
            clean, c = redact(v)
            total += sum(c.values())
            return clean
        if isinstance(v, dict):
            return {k: walk(x) for k, x in v.items()}
        if isinstance(v, list):
            return [walk(x) for x in v]
        return v

    return walk(value), total
