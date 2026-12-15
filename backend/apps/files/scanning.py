"""
Scan engine interface (Spec 07 task 9).

A scanner gets the stored file and its first bytes and returns a `ScanResult`. The default
`NoopScanner` runs no antivirus: it checks that the real content matches the extension (magic
bytes) and records the sniffed type. A ClamAV scanner is a second class with the same method
(see docs/files.md); select it with FILES_SCANNER=<dotted path>.
"""

from __future__ import annotations

from dataclasses import dataclass

from django.conf import settings
from django.utils.module_loading import import_string

from .policy import extension

# (magic bytes at offset 0, sniffed mime). WebP is checked separately (RIFF....WEBP).
_MAGIC = (
    (b"\x89PNG\r\n\x1a\n", "image/png"),
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"GIF87a", "image/gif"),
    (b"GIF89a", "image/gif"),
    (b"%PDF-", "application/pdf"),
    (b"PK\x03\x04", "application/zip"),  # also docx, xlsx, pptx
    (b"MZ", "application/x-msdownload"),  # Windows executable
    (b"\x7fELF", "application/x-elf"),  # Linux executable
    (b"#!", "text/x-script"),  # shell or interpreter script
)
_ZIP_FAMILY = {"zip", "docx", "xlsx", "pptx", "odt", "jar"}
_EXPECT = {  # extension -> sniffed types that are acceptable
    "png": {"image/png"},
    "jpg": {"image/jpeg"},
    "jpeg": {"image/jpeg"},
    "gif": {"image/gif"},
    "webp": {"image/webp"},
    "pdf": {"application/pdf"},
}
_BAD = {"application/x-msdownload", "application/x-elf", "text/x-script"}


@dataclass
class ScanResult:
    status: str  # "clean" | "blocked" | "error"
    mime: str = ""
    detail: str = ""


def sniff(head: bytes) -> str:
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image/webp"
    for magic, mime in _MAGIC:
        if head.startswith(magic):
            return mime
    return "application/octet-stream"


class Scanner:
    def scan(self, stored, head: bytes) -> ScanResult:  # pragma: no cover - interface
        raise NotImplementedError


class NoopScanner(Scanner):
    """No antivirus. Blocks executables and files whose bytes do not match their extension."""

    def scan(self, stored, head: bytes) -> ScanResult:
        sniffed = sniff(head)
        if sniffed in _BAD:
            return ScanResult("blocked", sniffed, "executable content")
        ext = extension(stored.original_name)
        expected = _EXPECT.get(ext)
        if expected and sniffed not in expected:
            return ScanResult("blocked", sniffed, "content does not match the file extension")
        if ext in _ZIP_FAMILY and sniffed != "application/zip":
            return ScanResult("blocked", sniffed, "content does not match the file extension")
        return ScanResult("clean", sniffed if sniffed != "application/octet-stream" else "")


def get_scanner() -> Scanner:
    return import_string(settings.FILES_SCANNER)()
