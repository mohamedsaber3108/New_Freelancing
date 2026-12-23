"""Stored files (Spec 07 requirement 5). The bytes live in S3 or under the private local root."""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class FileScope(models.TextChoices):
    MESSAGE = "message", "Message attachment"
    DELIVERABLE = "deliverable", "Project deliverable"
    PORTFOLIO = "portfolio", "Portfolio item"
    DOCUMENT = "document", "Document"


class UploadStatus(models.TextChoices):
    UPLOADING = "uploading", "Uploading"
    READY = "ready", "Ready"
    ABORTED = "aborted", "Aborted"


class ScanStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    CLEAN = "clean", "Clean"
    BLOCKED = "blocked", "Blocked"  # type check failed or the scanner found something
    ERROR = "error", "Error"


class StoredFile(BaseModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="stored_files"
    )
    scope = models.CharField(max_length=16, choices=FileScope.choices)
    # What the file belongs to: a conversation uuid (message) or a project uuid (deliverable).
    context_id = models.CharField(max_length=64, blank=True, default="", db_index=True)
    original_name = models.CharField(max_length=255)
    key = models.CharField(max_length=255, unique=True)  # random, never the user's file name
    size = models.PositiveBigIntegerField(default=0)  # declared at start, measured at complete
    mime = models.CharField(max_length=120, default="application/octet-stream")
    sha256 = models.CharField(max_length=64, blank=True, default="")
    status = models.CharField(
        max_length=10, choices=UploadStatus.choices, default=UploadStatus.UPLOADING
    )
    scan_status = models.CharField(
        max_length=10, choices=ScanStatus.choices, default=ScanStatus.PENDING
    )
    scan_detail = models.CharField(max_length=300, blank=True, default="")
    backend = models.CharField(max_length=8, default="local")  # local|s3
    upload_id = models.CharField(max_length=255, blank=True, default="")  # S3 multipart id

    class Meta:
        db_table = "files_stored_file"
        ordering = ["-created_at"]
