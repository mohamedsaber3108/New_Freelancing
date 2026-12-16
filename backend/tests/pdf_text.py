"""Read the text back out of a PDF made by apps.core.pdf (reportlab), without a PDF library.

It follows the same path a viewer takes for "select and copy": page content streams, the font in
use, and the font's ToUnicode map. Text comes back in drawing order, one string per `Tj`.
"""

from __future__ import annotations

import base64
import re
import unicodedata
import zlib

_OBJ = re.compile(rb"(\d+) 0 obj\s*(.*?)endobj", re.S)
_STREAM = re.compile(rb"^(.*?)stream\r?\n(.*?)\r?\n?endstream", re.S)


def _objects(data: bytes) -> dict[int, tuple[bytes, bytes]]:
    out = {}
    for m in _OBJ.finditer(data):
        head, body = m.group(2), b""
        s = _STREAM.match(head)
        if s:
            head, raw = s.group(1), s.group(2).strip()
            if b"ASCII85Decode" in head:
                raw = base64.a85decode(raw[:-2] if raw.endswith(b"~>") else raw)
            if b"FlateDecode" in head:
                raw = zlib.decompress(raw)
            body = raw
        out[int(m.group(1))] = (head, body)
    return out


def _cmap(body: bytes) -> dict[int, str]:
    """Code to text from the `beginbfchar` pairs (reportlab writes no ranges)."""
    table = {}
    for m in re.finditer(rb"^<([0-9A-Fa-f]{2})> <([0-9A-Fa-f]{4,})>$", body, re.M):
        uni = bytes.fromhex(m.group(2).decode()).decode("utf-16-be")
        if uni != "\x00":
            table[int(m.group(1), 16)] = uni
    return table


def _unescape(raw: bytes) -> bytes:
    out, i = bytearray(), 0
    while i < len(raw):
        c = raw[i : i + 1]
        if c == b"\\":
            nxt = raw[i + 1 : i + 2]
            octal = re.match(rb"[0-7]{1,3}", raw[i + 1 :])
            if octal:
                out.append(int(octal.group(0), 8))
                i += 1 + len(octal.group(0))
                continue
            out += {b"n": b"\n", b"r": b"\r", b"t": b"\t"}.get(nxt, nxt)
            i += 2
        else:
            out += c
            i += 1
    return bytes(out)


def extract_text(data: bytes) -> list[str]:
    """Strings in drawing order: the characters a viewer would copy from each `Tj`."""
    objs = _objects(data)
    fonts: dict[bytes, dict[int, str] | None] = {}
    for head, _ in objs.values():
        for m in re.finditer(rb"/(F\d+(?:\+\d+)?) (\d+) 0 R", head):
            f_head, _ = objs[int(m.group(2))]
            tu = re.search(rb"/ToUnicode (\d+) 0 R", f_head)
            fonts[m.group(1)] = _cmap(objs[int(tu.group(1))][1]) if tu else None
    texts = []
    for head, body in objs.values():
        if b"BT" not in body:
            continue
        cmap: dict[int, str] | None = None
        for m in re.finditer(rb"/(F\d+(?:\+\d+)?) [\d.]+ Tf|\(((?:\\.|[^\\)])*)\) Tj", body, re.S):
            if m.group(1):
                cmap = fonts.get(m.group(1))
                continue
            raw = _unescape(m.group(2))
            texts.append(
                "".join(cmap.get(b, "") for b in raw) if cmap else raw.decode("cp1252", "replace")
            )
    return texts


def has_arabic_phrase(texts: list[str], phrase: str) -> bool:
    """True when a right-to-left phrase was drawn. The text is stored in visual order with joined
    letter forms: NFKC turns those back into base letters, and a pure Arabic run reads reversed."""
    drawn = unicodedata.normalize("NFKC", "".join(texts))
    return phrase[::-1] in drawn
