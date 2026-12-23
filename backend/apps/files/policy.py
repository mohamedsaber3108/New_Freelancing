"""What may be uploaded: type and size rules per scope (Spec 07 requirement 5.1, 5.3)."""

from __future__ import annotations

from .models import FileScope

MB = 1024 * 1024
GB = 1024 * MB
LIMITS = {"image": 20 * MB, "document": 100 * MB, "deliverable": 2 * GB}

IMAGE_EXT = {"png", "jpg", "jpeg", "gif", "webp"}
DOCUMENT_EXT = {
    "pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "txt", "csv", "md", "rtf", "odt", "zip",
}  # fmt: skip
EXECUTABLE_EXT = {
    "exe", "dll", "bat", "cmd", "com", "scr", "msi", "sh", "ps1", "vbs", "jar", "apk", "app",
    "bin", "run", "js", "mjs", "pif", "lnk", "hta",
}  # fmt: skip
# Shown as a download, never rendered by the browser.
NEVER_INLINE_EXT = {"html", "htm", "xhtml", "svg", "svgz", "xml", "js", "mjs"}
# Safe to show inline: raster images and PDF only.
INLINE_MIME = {"image/png", "image/jpeg", "image/gif", "image/webp", "application/pdf"}


def extension(name: str) -> str:
    return name.rsplit(".", 1)[-1].lower() if "." in name else ""


class UploadRejected(ValueError):
    pass


def max_size(scope: str, name: str) -> int:
    ext = extension(name)
    if scope == FileScope.DELIVERABLE:
        return LIMITS["deliverable"]
    return LIMITS["image"] if ext in IMAGE_EXT else LIMITS["document"]


def check_upload(scope: str, name: str, size: int) -> None:
    """Raise `UploadRejected` with a short reason. Called before any byte is accepted."""
    ext = extension(name)
    if ext in EXECUTABLE_EXT:
        raise UploadRejected("Executable files cannot be uploaded.")
    if scope not in FileScope.values:
        raise UploadRejected("Unknown upload scope.")
    if scope != FileScope.DELIVERABLE and ext not in IMAGE_EXT | DOCUMENT_EXT:
        raise UploadRejected("This file type is not allowed here.")
    if size <= 0:
        raise UploadRejected("The file is empty.")
    if size > max_size(scope, name):
        raise UploadRejected("The file is larger than the limit for its type.")


def disposition_for(mime: str, name: str, want_inline: bool) -> str:
    """`inline` only for raster images and PDF; everything else downloads."""
    if want_inline and mime in INLINE_MIME and extension(name) not in NEVER_INLINE_EXT:
        return "inline"
    return "attachment"
