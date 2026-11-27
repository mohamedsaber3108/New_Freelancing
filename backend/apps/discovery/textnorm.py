"""Arabic/English text normalisation for search (no DB, no deps)."""

from __future__ import annotations

import re

_DIACRITICS = re.compile("[\u064b-\u0652\u0670\u0640]")  # tashkeel, dagger alef, tatweel
_MAP = str.maketrans(
    {
        "أ": "ا",
        "إ": "ا",
        "آ": "ا",
        "ٱ": "ا",
        "ى": "ي",
        "ئ": "ي",
        "ؤ": "و",
        "ة": "ه",
        "ی": "ي",  # Persian yeh
        "ک": "ك",  # Persian kaf
    }
    | {ord(c): str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")}
    | {ord(c): str(i) for i, c in enumerate("۰۱۲۳۴۵۶۷۸۹")}
)


def normalize(text) -> str:
    """Casefold, strip diacritics/tatweel, unify alef/yeh/hamza/taa-marbuta forms and digits."""
    if not text:
        return ""
    return _DIACRITICS.sub("", str(text)).translate(_MAP).casefold().strip()


def tokens(query) -> list[str]:
    return normalize(query).split()


def matches(query_tokens: list[str], *fields) -> bool:
    """True when every query token occurs in the normalised, joined fields (empty query: True)."""
    if not query_tokens:
        return True
    hay = normalize(" ".join(str(f) for f in fields if f))
    return all(t in hay for t in query_tokens)
