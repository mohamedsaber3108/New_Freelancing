"""
Small PDF writer on the standard library and Pillow (already a dependency). No new package.

`render_pdf(title, lines, rtl=False)` returns the bytes of an A4 document:
- Text that fits Latin-1 (English) is written as real PDF text in Helvetica, so it can be selected
  and searched.
- Anything else (Arabic) is drawn with Pillow's text layout (libraqm: joining and right-to-left
  order are done by the font engine) onto a page image, which is embedded in the PDF. The text of
  those pages is not selectable. Moving to a PDF library with font embedding is the upgrade.

The output has no dates and no random ids, so the same input gives the same bytes. That lets a
caller hash the file and store the hash as proof of what was signed.
"""

from __future__ import annotations

import os
import zlib

PAGE_W, PAGE_H = 595, 842  # A4 in points
DPI_SCALE = 2  # raster pages are drawn at 2 px per point (144 dpi)
MARGIN = 50
LEADING = 16

_FONT_CANDIDATES = (
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/google-noto-vf/NotoSansArabic[wght].ttf",
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
)


class PdfUnavailable(RuntimeError):
    """No usable font was found for non-Latin text. Nothing is rendered wrongly."""


def _font_path() -> str:
    override = os.environ.get("PDF_FONT_PATH", "")
    for path in ((override,) if override else ()) + _FONT_CANDIDATES:
        if path and os.path.exists(path):
            return path
    raise PdfUnavailable("No font with Arabic glyphs was found. Set PDF_FONT_PATH.")


def _is_latin(text: str) -> bool:
    try:
        text.encode("cp1252")
        return True
    except UnicodeEncodeError:
        return False


def _assemble(objects: list[bytes]) -> bytes:
    """objects[i] is the body of object i+1. Object 1 must be the catalog."""
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode() + b"0000000000 65535 f \n"
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    )
    return bytes(out)


def _stream(dict_body: str, data: bytes) -> bytes:
    return f"<< {dict_body} /Length {len(data)} >>\nstream\n".encode() + data + b"\nendstream"


def _wrap(text: str, width_chars: int) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width_chars:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + ([cur] if cur else [""])


def _escape(text: str) -> bytes:
    raw = text.encode("cp1252")
    return raw.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def _text_pdf(title: str, lines: list[str]) -> bytes:
    per_page = (PAGE_H - 2 * MARGIN) // LEADING - 2
    flat = [row for line in lines for row in _wrap(line, 90)]
    pages = [flat[i : i + per_page] for i in range(0, len(flat), per_page)] or [[]]
    objects: list[bytes] = [b""] * 3  # catalog, pages, font; filled below
    kids = []
    for rows in pages:
        content = bytearray(b"BT /F1 11 Tf %d TL %d %d Td\n" % (LEADING, MARGIN, PAGE_H - MARGIN))
        content += b"/F1 14 Tf (" + _escape(title) + b") Tj T* T*\n/F1 11 Tf\n"
        for row in rows:
            content += b"(" + _escape(row) + b") Tj T*\n"
        content += b"ET"
        objects.append(_stream("/Filter /FlateDecode", zlib.compress(bytes(content))))
        content_id = len(objects)
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_W} {PAGE_H}] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >>".encode()
        )
        kids.append(f"{len(objects)} 0 R")
    objects[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>".encode()
    objects[2] = (
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"
    )
    return _assemble(objects)


def _image_pdf(title: str, lines: list[str], rtl: bool) -> bytes:
    from PIL import Image, ImageDraw, ImageFont

    path = _font_path()
    body = ImageFont.truetype(path, 11 * DPI_SCALE, layout_engine=ImageFont.Layout.RAQM)
    head = ImageFont.truetype(path, 15 * DPI_SCALE, layout_engine=ImageFont.Layout.RAQM)
    width, height = PAGE_W * DPI_SCALE, PAGE_H * DPI_SCALE
    margin, leading = MARGIN * DPI_SCALE, LEADING * DPI_SCALE
    direction = "rtl" if rtl else "ltr"
    max_w = width - 2 * margin
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))

    def wrap(text: str) -> list[str]:
        rows, cur = [], ""
        for w in text.split():
            trial = f"{cur} {w}".strip()
            if cur and probe.textlength(trial, font=body, direction=direction) > max_w:
                rows.append(cur)
                cur = w
            else:
                cur = trial
        return rows + ([cur] if cur else [""])

    rows = [("h", title), ("b", "")] + [("b", r) for line in lines for r in wrap(line)]
    per_page = (height - 2 * margin) // leading
    pages = [rows[i : i + per_page] for i in range(0, len(rows), per_page)]
    objects: list[bytes] = [b"", b""]
    kids = []
    for chunk in pages:
        img = Image.new("L", (width, height), 255)
        draw = ImageDraw.Draw(img)
        y = margin
        for kind, text in chunk:
            font = head if kind == "h" else body
            if text:
                w = draw.textlength(text, font=font, direction=direction)
                x = width - margin - w if rtl else margin
                draw.text((x, y), text, font=font, fill=0, direction=direction)
            y += leading
        objects.append(
            _stream(
                f"/Type /XObject /Subtype /Image /Width {width} /Height {height} "
                "/ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /FlateDecode",
                zlib.compress(img.tobytes(), 9),
            )
        )
        image_id = len(objects)
        draw_cmd = f"q {PAGE_W} 0 0 {PAGE_H} 0 0 cm /Im0 Do Q".encode()
        objects.append(_stream("", draw_cmd))
        content_id = len(objects)
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_W} {PAGE_H}] "
            f"/Resources << /XObject << /Im0 {image_id} 0 R >> >> "
            f"/Contents {content_id} 0 R >>".encode()
        )
        kids.append(f"{len(objects)} 0 R")
    objects[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>".encode()
    return _assemble(objects)


def render_pdf(title: str, lines: list[str], *, rtl: bool = False) -> bytes:
    """Build the document. Raises PdfUnavailable when Arabic is needed and no font exists."""
    if not rtl and _is_latin(title) and all(_is_latin(line) for line in lines):
        return _text_pdf(title, lines)
    return _image_pdf(title, lines, rtl)
