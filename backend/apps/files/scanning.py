"""
Scan engine interface (Spec 07 task 9).

A scanner gets the stored file and its first bytes and returns a `ScanResult`. The default
`NoopScanner` runs no antivirus: it checks that the real content matches the extension (magic
bytes) and records the sniffed type. `ClamScanner` adds a clamd INSTREAM scan
(see docs/files.md); select it with FILES_SCANNER=apps.files.scanning.ClamScanner.
"""

from __future__ import annotations

import socket
import struct
from dataclasses import dataclass

from django.conf import settings
from django.utils.module_loading import import_string

from . import storage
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


class ClamScanner(Scanner):
    """Magic-byte check first, then the whole stored file is streamed to clamd (INSTREAM, TCP).

    `error` means clamd was unreachable or answered badly: the file stays pending for a retry.
    """

    CHUNK = 65536

    def scan(self, stored, head: bytes) -> ScanResult:
        pre = NoopScanner().scan(stored, head)
        if pre.status != "clean":
            return pre
        try:
            reply = self._instream(self._chunks(stored))
        except (OSError, ValueError) as exc:  # socket errors and timeouts are OSError
            return ScanResult("error", pre.mime, f"clamd unavailable: {exc}"[:300])
        if reply.endswith("FOUND"):
            signature = reply.split(":", 1)[-1].replace("FOUND", "").strip()
            return ScanResult("blocked", pre.mime, f"malware: {signature}")
        if reply.endswith("OK"):
            return ScanResult("clean", pre.mime)
        return ScanResult("error", pre.mime, f"clamd replied: {reply}"[:300])

    @staticmethod
    def _chunks(stored):
        if stored.backend == "s3":
            return storage.s3_iter_chunks(stored.key)
        return storage.local_iter_chunks(stored.key)

    def _instream(self, chunks) -> str:
        timeout = settings.CLAMAV_TIMEOUT_S
        with socket.create_connection((settings.CLAMAV_HOST, settings.CLAMAV_PORT), timeout) as s:
            s.settimeout(timeout)
            s.sendall(b"zINSTREAM\0")
            for chunk in chunks:
                for i in range(0, len(chunk), self.CHUNK):  # clamd caps each frame
                    part = chunk[i : i + self.CHUNK]
                    s.sendall(struct.pack(">I", len(part)) + part)
            s.sendall(struct.pack(">I", 0))
            data = b""
            while not data.endswith(b"\0"):
                more = s.recv(4096)
                if not more:
                    break
                data += more
        return data.rstrip(b"\0").decode("utf-8", "replace").strip()


def get_scanner() -> Scanner:
    return import_string(settings.FILES_SCANNER)()
