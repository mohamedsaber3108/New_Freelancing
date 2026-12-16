"""
PDF writer on reportlab, with Arabic shaping (arabic-reshaper) and bidi ordering (python-bidi).

`render_pdf(title, lines, rtl=False)` returns the bytes of an A4 document:
- English (Latin-1) text is written in Helvetica, one text object per line.
- Anything else (Arabic) is written with the vendored Noto Naskh Arabic font
  (`backend/assets/fonts`, SIL OFL 1.1, licence file beside it). The font is embedded as a subset
  with a ToUnicode map, so the text can be selected, copied and searched. Letters are joined by
  arabic-reshaper and put in visual order by python-bidi before they are drawn.

The canvas runs in `invariant` mode: no creation date and no random document id, so the same
input gives the same bytes. A caller can hash the file and keep the hash as proof of what was
signed. Set `PDF_FONT_PATH` to use another Arabic-capable TrueType font.
"""

from __future__ import annotations

import io
import os
from pathlib import Path

PAGE_W, PAGE_H = 595.27, 841.89  # A4 in points
MARGIN = 50
LEADING = 16
_FONT_NAME = "UsamNaskh"
_VENDORED_FONT = Path(__file__).resolve().parents[2] / "assets" / "fonts" / "NotoNaskhArabic.ttf"
_registered: set[str] = set()


class PdfUnavailable(RuntimeError):
    """No usable font was found for non-Latin text. Nothing is rendered wrongly."""


def _font_path() -> str:
    override = os.environ.get("PDF_FONT_PATH", "")
    for path in (override, str(_VENDORED_FONT)):
        if path and os.path.exists(path):
            return path
    raise PdfUnavailable("No font with Arabic glyphs was found. Set PDF_FONT_PATH.")


def _is_latin(text: str) -> bool:
    try:
        text.encode("cp1252")
        return True
    except UnicodeEncodeError:
        return False


def _register_font() -> str:
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    path = _font_path()
    if _registered != {path}:
        pdfmetrics.registerFont(TTFont(_FONT_NAME, path))
        _registered.clear()
        _registered.add(path)
    return _FONT_NAME


def _visual(text: str, rtl: bool) -> str:
    """Joined letters in visual (left to right) order, ready to draw."""
    from arabic_reshaper import reshape
    from bidi import get_display

    if not text:
        return text
    return get_display(reshape(text), base_dir="R" if rtl else "L")


def _runs(text: str) -> list[tuple[str, str]]:
    """Split drawn text into (font kind, text) runs: Latin-1 characters use Helvetica because the
    Arabic font has no Latin letters; everything else uses the Arabic font."""
    runs: list[tuple[str, str]] = []
    for ch in text:
        kind = "latin" if _is_latin(ch) else "arabic"
        if runs and runs[-1][0] == kind:
            runs[-1] = (kind, runs[-1][1] + ch)
        else:
            runs.append((kind, ch))
    return runs


def render_pdf(title: str, lines: list[str], *, rtl: bool = False) -> bytes:
    """Build the document. Raises PdfUnavailable when Arabic is needed and no font exists."""
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from reportlab.pdfgen.canvas import Canvas

    latin = not rtl and _is_latin(title) and all(_is_latin(line) for line in lines)
    arabic_font = "Helvetica" if latin else _register_font()
    max_w = PAGE_W - 2 * MARGIN
    size = 11

    def shown(text: str) -> str:
        return text if latin else _visual(text, rtl)

    def face(kind: str) -> str:
        return "Helvetica" if kind == "latin" else arabic_font

    def width(out: str, fsize: float) -> float:
        return sum(stringWidth(t, face(k), fsize) for k, t in _runs(out))

    def wrap(text: str) -> list[str]:
        rows, cur = [], ""
        for w in text.split():
            trial = f"{cur} {w}".strip()
            if cur and width(shown(trial), size) > max_w:
                rows.append(cur)
                cur = w
            else:
                cur = trial
        return rows + ([cur] if cur else [""])

    rows = [("h", title), ("b", "")] + [("b", r) for line in lines for r in wrap(line)]
    per_page = int((PAGE_H - 2 * MARGIN) // LEADING)
    buf = io.BytesIO()
    pdf = Canvas(buf, pagesize=(PAGE_W, PAGE_H), invariant=1, pageCompression=1)
    pdf.setTitle(title)
    for start in range(0, len(rows), per_page):
        y = PAGE_H - MARGIN
        for kind, text in rows[start : start + per_page]:
            if text:
                fsize = 14 if kind == "h" else size
                out = shown(text)
                x = PAGE_W - MARGIN - width(out, fsize) if rtl else MARGIN
                for k, t in _runs(out):
                    pdf.setFont(face(k), fsize)
                    pdf.drawString(x, y, t)
                    x += stringWidth(t, face(k), fsize)
            y -= LEADING
        pdf.showPage()
    pdf.save()
    return buf.getvalue()
