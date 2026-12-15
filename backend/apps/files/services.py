"""Upload lifecycle and download permission checks. Views stay thin and call these."""

from __future__ import annotations

import uuid as uuid_lib

from django.conf import settings
from django.core import signing
from django.db import transaction

from apps.core import audit
from apps.platform.models import Conversation

from . import policy, storage
from .models import FileScope, ScanStatus, StoredFile, UploadStatus
from .scanning import get_scanner

SIGN_SALT = "files.download"


class FileError(Exception):
    """Carries a short, user-safe reason and an HTTP status."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message = message
        self.status = status


# ── permission ──────────────────────────────────────────────────────────────────
def can_access(user, f: StoredFile) -> bool:
    """Owner, or a member of the conversation / project the file belongs to."""
    if f.owner_id == user.pk:
        return True
    if f.scope == FileScope.MESSAGE and f.context_id:
        return Conversation.objects.filter(uuid=_uuid(f.context_id), members=user).exists()
    if f.scope == FileScope.DELIVERABLE and f.context_id:
        from apps.engagement.models import Project

        return (
            Project.objects.filter(uuid=_uuid(f.context_id)).filter(models_q_party(user)).exists()
        )
    return False


def models_q_party(user):
    from django.db.models import Q

    return Q(client_user=user) | Q(provider__owner_user=user)


def _uuid(value: str):
    try:
        return uuid_lib.UUID(str(value))
    except ValueError:
        return uuid_lib.UUID(int=0)


def _check_context_allowed(user, scope: str, context_id: str) -> None:
    """The uploader must belong to the context they attach the file to."""
    if scope == FileScope.MESSAGE:
        if not Conversation.objects.filter(uuid=_uuid(context_id), members=user).exists():
            raise FileError("Conversation not found.", 404)
    elif scope == FileScope.DELIVERABLE:
        from apps.engagement.models import Project

        if not Project.objects.filter(uuid=_uuid(context_id)).filter(models_q_party(user)).exists():
            raise FileError("Project not found.", 404)


# ── upload ──────────────────────────────────────────────────────────────────────
def start_upload(user, *, name: str, size: int, mime: str, scope: str, context_id: str) -> dict:
    name = (name or "").strip().replace("\x00", "")[:255]
    if not name:
        raise FileError("A file name is required.")
    try:
        policy.check_upload(scope, name, size)
    except policy.UploadRejected as exc:
        raise FileError(str(exc)) from exc
    _check_context_allowed(user, scope, context_id)
    use_s3 = storage.s3_enabled()
    if not use_s3 and size > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise FileError(f"Local uploads are limited to {settings.MAX_UPLOAD_SIZE_MB} MB.")
    f = StoredFile.objects.create(
        owner=user,
        scope=scope,
        context_id=context_id if scope in (FileScope.MESSAGE, FileScope.DELIVERABLE) else "",
        original_name=name,
        key=storage.new_key(),
        size=size,
        mime=(mime or "application/octet-stream")[:120],
        backend="s3" if use_s3 else "local",
    )
    out = {"id": str(f.uuid), "backend": f.backend, "maxBytes": policy.max_size(scope, name)}
    if use_s3:
        f.upload_id, part_size, parts = storage.s3_start(f.key, f.mime, size)
        f.save(update_fields=["upload_id", "updated_at"])
        out.update({"partSize": part_size, "parts": parts})
    else:
        out["uploadUrl"] = f"/api/v1/files/uploads/{f.uuid}/content"
    return out


def get_own_upload(user, file_uuid) -> StoredFile:
    f = StoredFile.objects.filter(uuid=file_uuid, owner=user).first()
    if not f:
        raise FileError("File not found.", 404)
    return f


def save_local_content(f: StoredFile, chunks) -> None:
    if f.backend != "local" or f.status != UploadStatus.UPLOADING:
        raise FileError("This upload does not accept content.", 409)
    try:
        _size, digest = storage.local_write(f.key, chunks, f.size)
    except ValueError as exc:
        raise FileError("The file is larger than it was declared to be.", 413) from exc
    f.sha256 = digest  # `size` stays as declared; finish_upload compares it with the real size
    f.save(update_fields=["sha256", "updated_at"])


def finish_upload(user, f: StoredFile, *, parts=None, sha256: str = "") -> StoredFile:
    """Verify size, mark ready, scan. Local files are scanned now; S3 files by the engine."""
    if f.status != UploadStatus.UPLOADING:
        raise FileError("This upload is already finished.", 409)
    declared = f.size
    if f.backend == "s3":
        if not parts:
            raise FileError("Send the part numbers and ETags.")
        try:
            real = storage.s3_complete(f.key, f.upload_id, parts)
        except Exception as exc:  # noqa: BLE001 - boto errors vary; the user gets one message
            raise FileError("The storage service rejected the upload.", 502) from exc
        if sha256:
            f.sha256 = sha256[:64].lower()  # shortcut: client-reported for S3, see docs/files.md
    else:
        if not storage.local_exists(f.key):
            raise FileError("No content was uploaded.")
        real = storage.local_size(f.key)
    limit = policy.max_size(f.scope, f.original_name)
    if real != declared or real > limit or real <= 0:
        _discard(f)
        raise FileError("The uploaded size does not match what was declared.")
    f.size = real
    f.status = UploadStatus.READY
    f.scan_status = ScanStatus.PENDING
    f.save(update_fields=["size", "sha256", "status", "scan_status", "updated_at"])
    audit.record("file.uploaded", resource_type="stored_file", resource_id=str(f.uuid), actor=user)
    if f.backend == "local":
        run_scan(f.uuid)
    else:
        from apps.engine import runner

        with transaction.atomic():
            runner.enqueue("files.scan", {"file_uuid": str(f.uuid)})
    f.refresh_from_db()
    return f


def _open_s3_upload(f: StoredFile) -> StoredFile:
    if f.backend != "s3" or f.status != UploadStatus.UPLOADING or not f.upload_id:
        raise FileError("This upload has no open multipart session.", 409)
    return f


def sign_part(f: StoredFile, number: int) -> dict:
    """A presigned URL for one part (the Uppy multipart client asks for parts one at a time)."""
    _open_s3_upload(f)
    if not 1 <= number <= storage.MAX_PARTS:
        raise FileError(f"Part number must be 1 to {storage.MAX_PARTS}.")
    return {"number": number, "url": storage.s3_sign_part(f.key, f.upload_id, number)}


def list_parts(f: StoredFile) -> list[dict]:
    _open_s3_upload(f)
    try:
        return storage.s3_list_parts(f.key, f.upload_id)
    except Exception as exc:  # noqa: BLE001 - boto errors vary
        raise FileError("The storage service could not list the parts.", 502) from exc


def abort_upload(user, f: StoredFile) -> None:
    """Cancel an unfinished upload and free what it holds. Safe to call twice."""
    if f.status == UploadStatus.ABORTED:
        return
    if f.status != UploadStatus.UPLOADING:
        raise FileError("Only an unfinished upload can be cancelled.", 409)
    try:
        if f.backend == "s3" and f.upload_id:
            storage.s3_abort(f.key, f.upload_id)
        elif f.backend == "local":
            storage.local_delete(f.key)
    except Exception:  # noqa: BLE001 - the row is still marked aborted below
        pass
    f.status = UploadStatus.ABORTED
    f.save(update_fields=["status", "updated_at"])
    audit.record("file.upload_aborted", resource_type="stored_file", resource_id=str(f.uuid), actor=user)


def _discard(f: StoredFile) -> None:
    try:
        if f.backend == "s3":
            storage.s3_delete(f.key)
        else:
            storage.local_delete(f.key)
    except Exception:  # noqa: BLE001 - cleanup only
        pass
    f.status = UploadStatus.ABORTED
    f.save(update_fields=["status", "updated_at"])


def run_scan(file_uuid) -> StoredFile:
    f = StoredFile.objects.get(uuid=file_uuid)
    if f.status != UploadStatus.READY or f.scan_status != ScanStatus.PENDING:
        return f
    head = storage.s3_head_bytes(f.key) if f.backend == "s3" else storage.local_head_bytes(f.key)
    result = get_scanner().scan(f, head)
    f.scan_status = result.status
    f.scan_detail = result.detail[:300]
    if result.mime:
        f.mime = result.mime
    f.save(update_fields=["scan_status", "scan_detail", "mime", "updated_at"])
    return f


# ── download ────────────────────────────────────────────────────────────────────
def download_link(user, f: StoredFile, *, inline: bool = False) -> dict:
    if not can_access(user, f):
        raise FileError("File not found.", 404)  # 404, so ids do not leak
    if f.status != UploadStatus.READY:
        raise FileError("File not found.", 404)
    if f.scan_status == ScanStatus.PENDING:
        raise FileError("The file is still being checked. Try again in a moment.", 409)
    if f.scan_status != ScanStatus.CLEAN:
        raise FileError("This file was blocked by the safety check.", 403)
    ttl = settings.FILES_DOWNLOAD_TTL_S
    disposition = policy.disposition_for(f.mime, f.original_name, inline)
    if f.backend == "s3":
        url = storage.s3_download_url(f.key, f.original_name, disposition, f.mime, ttl)
    else:
        token = signing.dumps({"f": str(f.uuid), "d": disposition}, salt=SIGN_SALT)
        url = f"/api/v1/files/content/{token}"
    return {"url": url, "expiresIn": ttl, "name": f.original_name, "disposition": disposition}


def open_signed(token: str) -> tuple[StoredFile, str]:
    """Resolve a local download token. Expired or tampered tokens raise FileError 403."""
    try:
        data = signing.loads(token, salt=SIGN_SALT, max_age=settings.FILES_DOWNLOAD_TTL_S)
    except signing.BadSignature as exc:
        raise FileError("This link has expired.", 403) from exc
    f = StoredFile.objects.filter(
        uuid=data["f"], status=UploadStatus.READY, scan_status=ScanStatus.CLEAN, backend="local"
    ).first()
    if not f:
        raise FileError("File not found.", 404)
    return f, data["d"]


def file_dict(f: StoredFile) -> dict:
    return {
        "id": str(f.uuid),
        "name": f.original_name,
        "size": f.size,
        "mime": f.mime,
        "scope": f.scope,
        "scanStatus": f.scan_status,
    }
