"""
Contact masking for messages sent before a contract exists (Spec 07, requirement 3).

`mask_text(text)` returns `(masked_text, findings)`. A finding is `{"kind", "start", "end"}`
(offsets in the original text). The matched text is never stored in a finding, so logs and
FraudSignal rows carry no phone number or email.

What it catches
- phone numbers: Western, Arabic-Indic (٠-٩) and Persian (۰-۹) digits, separators between
  digits (spaces, dots, dashes, slashes), and digit words in English and Arabic (Egyptian
  dialect too). A run of 8 or more digits is treated as a phone number; a plain date is not.
- emails, including "name at gmail dot com" spelled out
- links, `wa.me`, `t.me` and bare domains
- handles (`@name`) and messaging-app phrases (WhatsApp, Telegram, "كلمني على")
- payment requests that move money off the platform (InstaPay, Vodafone Cash, IBAN, PayPal)

shortcut: regular expressions only. Presidio (named in the design) is a large new dependency
and was not on the wave-2 allow-list; the `mask_text` signature is the seam if it is added.
Obfuscation we do not catch: digits split across several messages, or digits drawn as
look-alike letters. Revisit when FraudSignal data shows what people actually try.
"""

from __future__ import annotations

import re

MASK = "•••"

# Arabic-Indic and Persian digits map to ASCII one to one, so offsets stay valid.
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")

_WORDS_EN = r"zero|oh|one|two|three|four|five|six|seven|eight|nine"
# Standard Arabic and Egyptian spellings (hamza and ta marbuta variants, no diacritics).
_WORDS_AR = (
    r"صفر|واحد|واحدة|اتنين|اثنين|إثنين|اثنان|اتنان|تلاتة|ثلاثة|ثلاثه|تلاته|"
    r"اربعة|أربعة|اربعه|أربعه|خمسة|خمسه|ستة|سته|سبعة|سبعه|تمانية|ثمانية|تمانيه|ثمانيه|"
    r"تسعة|تسعه"
)
_UNIT = rf"(?:\d+|(?:{_WORDS_EN})\b|(?:و)?(?:{_WORDS_AR}))"
_SEP = r"[\s.\-_/,()*+]{0,3}"
_RUN = re.compile(rf"(?<![\w])\+?{_UNIT}(?:{_SEP}{_UNIT})*", re.IGNORECASE)
_WORD_VALUE = re.compile(rf"^(?:{_WORDS_EN}|(?:و)?(?:{_WORDS_AR}))$", re.IGNORECASE)
_MIN_PHONE_DIGITS = 8
# A bare date such as 2026-01-15 or 15/01/2026 is not a phone number.
_DATE = re.compile(r"^(?:\d{4}[-/.]\d{1,2}[-/.]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4})$")

_EMAIL = re.compile(r"[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)+")
_EMAIL_SPELLED = re.compile(
    r"[\w.+\-]+\s*(?:\(at\)|\[at\]|\bat\b|@)\s*(?:gmail|yahoo|hotmail|outlook|icloud|live)"
    r"\s*(?:\(dot\)|\[dot\]|\bdot\b|\.)\s*[a-z]{2,}",
    re.IGNORECASE,
)
_LINK = re.compile(
    r"(?:https?://|www\.)\S+"
    r"|\b(?:wa\.me|t\.me|bit\.ly|tinyurl\.com|telegram\.me|linktr\.ee)/?\S*"
    r"|\b[a-z0-9\-]+\.(?:com|net|org|io|me|co|eg|app|ly|info|biz|xyz)(?:/\S*)?\b",
    re.IGNORECASE,
)
_HANDLE = re.compile(r"(?<![\w@])@[A-Za-z0-9_.]{3,}")
_APP = re.compile(
    r"whats\s*app|واتس(?:اب|آب)?|وتس(?:اب)?|telegram|تليجرام|تيليجرام|تلجرام|signal\s+app|"
    r"viber|فايبر|snap\s*chat|سناب|instagram|انستجرام|إنستجرام|"
    r"كلم(?:ني|نى)\s+(?:على|ع)|كلمني|اتصل\s+(?:بي|بيا|بى)|"
    r"call\s+me\s+(?:on|at)|text\s+me\s+(?:on|at)|"
    r"dm\s+me|رقمي|رقمى|my\s+number|my\s+email|ايميلي|إيميلي|اميلي",
    re.IGNORECASE,
)
_PAYMENT = re.compile(
    r"insta\s*pay|انستا\s*باي|إنستا\s*باي|فودافون\s*كاش|vodafone\s*cash|paypal|بايبال|iban|"
    r"wire\s+transfer|تحويل\s+بنكي|pay\s+me\s+(?:outside|directly|cash)|"
    r"(?:ادفع|دفع)\s*(?:لي|لى|ليا|لي)\s*(?:بره|برة|خارج)|"
    r"(?:بره|برة|خارج)\s+(?:المنصة|المنصه|الموقع)|outside\s+(?:the\s+)?(?:platform|site|usam)",
    re.IGNORECASE,
)


def _digit_value(unit: str) -> int:
    """How many digits one unit stands for: a number counts its digits, a word counts one."""
    return 1 if _WORD_VALUE.match(unit.strip(" +")) else sum(ch.isdigit() for ch in unit)


def _phone_spans(text: str) -> list[tuple[int, int, str]]:
    spans = []
    for m in _RUN.finditer(text):
        run = m.group(0)
        units = re.findall(_UNIT, run, re.IGNORECASE)
        if sum(_digit_value(u) for u in units) < _MIN_PHONE_DIGITS:
            continue
        if _DATE.match(run.strip()):
            continue
        spans.append((m.start(), m.end(), "phone"))
    return spans


def find_contacts(text: str) -> list[tuple[int, int, str]]:
    """Return `(start, end, kind)` spans, sorted and merged where they overlap."""
    norm = text.translate(_DIGITS)
    spans: list[tuple[int, int, str]] = []
    spans += [(m.start(), m.end(), "email") for m in _EMAIL.finditer(norm)]
    spans += [(m.start(), m.end(), "email") for m in _EMAIL_SPELLED.finditer(norm)]
    spans += [(m.start(), m.end(), "link") for m in _LINK.finditer(norm)]
    spans += [(m.start(), m.end(), "handle") for m in _HANDLE.finditer(norm)]
    spans += [(m.start(), m.end(), "app") for m in _APP.finditer(norm)]
    spans += [(m.start(), m.end(), "payment") for m in _PAYMENT.finditer(norm)]
    spans += _phone_spans(norm)
    spans.sort()
    merged: list[tuple[int, int, str]] = []
    for start, end, kind in spans:
        if merged and start <= merged[-1][1]:
            prev = merged[-1]
            merged[-1] = (prev[0], max(prev[1], end), prev[2])
        else:
            merged.append((start, end, kind))
    return merged


def mask_text(text: str) -> tuple[str, list[dict]]:
    """Replace every detected contact detail with `MASK`. Unchanged text has no findings."""
    spans = find_contacts(text)
    if not spans:
        return text, []
    out, pos = [], 0
    for start, end, _kind in spans:
        out.append(text[pos:start])
        out.append(MASK)
        pos = end
    out.append(text[pos:])
    return "".join(out), [{"kind": k, "start": s, "end": e} for s, e, k in spans]
