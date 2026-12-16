"""
Byte storage for StoredFile: S3 (presigned multipart) or a private local folder.

S3 is used only when FILES_BACKEND=s3 and FILES_S3_BUCKET is set; otherwise the local backend
serves, so a missing bucket never blocks development. The local folder is NOT under /media/.

shortcut: local files live in the web container's media volume, which the workers do not mount.
The local backend therefore scans inside the request (services.finish_upload). Use S3 when
workers must read files.
"""

from __future__ import annotations

import hashlib
import math
import os
import secrets
from pathlib import Path

from django.conf import settings
from django.utils import timezone

MIN_PART = 5 * 1024 * 1024  # S3 minimum for every part except the last
PART_SIZE = 16 * 1024 * 1024
MAX_PARTS = 10_000


def s3_enabled() -> bool:
    return settings.FILES_BACKEND == "s3" and bool(settings.FILES_S3_BUCKET)


def new_key() -> str:
    now = timezone.now()
    return f"uploads/{now:%Y/%m}/{secrets.token_hex(16)}"


def _s3():
    import boto3  # lazy: only needed when S3 is on

    from apps.engine.breaker import guarded

    return guarded(boto3.client("s3", region_name=settings.FILES_S3_REGION), "s3")


def local_path(key: str) -> Path:
    root = Path(settings.MEDIA_ROOT) / "_private"
    path = (root / key).resolve()
    if root.resolve() not in path.parents:  # keys are ours, but never trust a path join
        raise ValueError("bad storage key")
    return path


# ── S3 ──────────────────────────────────────────────────────────────────────────
def s3_start(key: str, mime: str, size: int) -> tuple[str, int, list[dict]]:
    """Open a multipart upload and presign every part. Returns (upload_id, part_size, parts)."""
    part_size = max(PART_SIZE, math.ceil(size / MAX_PARTS), MIN_PART)
    count = max(1, math.ceil(size / part_size))
    client = _s3()
    bucket = settings.FILES_S3_BUCKET
    upload_id = client.create_multipart_upload(Bucket=bucket, Key=key, ContentType=mime)["UploadId"]
    parts = [
        {
            "number": n,
            "url": client.generate_presigned_url(
                "upload_part",
                Params={"Bucket": bucket, "Key": key, "UploadId": upload_id, "PartNumber": n},
                ExpiresIn=3600,
            ),
        }
        for n in range(1, count + 1)
    ]
    return upload_id, part_size, parts


def s3_complete(key: str, upload_id: str, parts: list[dict]) -> int:
    """Join the parts and return the real object size."""
    client = _s3()
    bucket = settings.FILES_S3_BUCKET
    client.complete_multipart_upload(
        Bucket=bucket,
        Key=key,
        UploadId=upload_id,
        MultipartUpload={"Parts": [{"PartNumber": p["number"], "ETag": p["etag"]} for p in parts]},
    )
    return int(client.head_object(Bucket=bucket, Key=key)["ContentLength"])


def s3_sign_part(key: str, upload_id: str, number: int) -> str:
    """One presigned URL for one part. Uppy asks for parts as it goes."""
    return _s3().generate_presigned_url(
        "upload_part",
        Params={
            "Bucket": settings.FILES_S3_BUCKET,
            "Key": key,
            "UploadId": upload_id,
            "PartNumber": number,
        },
        ExpiresIn=3600,
    )


def s3_list_parts(key: str, upload_id: str) -> list[dict]:
    """Parts S3 already holds, so an interrupted upload can resume."""
    client = _s3()
    out: list[dict] = []
    marker = 0
    while True:
        page = client.list_parts(
            Bucket=settings.FILES_S3_BUCKET,
            Key=key,
            UploadId=upload_id,
            PartNumberMarker=marker,
            MaxParts=1000,
        )
        out += [
            {"number": p["PartNumber"], "etag": p["ETag"], "size": p["Size"]}
            for p in page.get("Parts", [])
        ]
        if not page.get("IsTruncated"):
            return out
        marker = page["NextPartNumberMarker"]


def s3_abort(key: str, upload_id: str) -> None:
    _s3().abort_multipart_upload(Bucket=settings.FILES_S3_BUCKET, Key=key, UploadId=upload_id)


def s3_delete(key: str) -> None:
    _s3().delete_object(Bucket=settings.FILES_S3_BUCKET, Key=key)


def s3_head_bytes(key: str, n: int = 8192) -> bytes:
    body = _s3().get_object(Bucket=settings.FILES_S3_BUCKET, Key=key, Range=f"bytes=0-{n - 1}")
    return body["Body"].read()


def s3_iter_chunks(key: str, n: int = 65536):
    body = _s3().get_object(Bucket=settings.FILES_S3_BUCKET, Key=key)
    return body["Body"].iter_chunks(n)


def s3_download_url(key: str, name: str, disposition: str, mime: str, ttl: int) -> str:
    safe = name.replace('"', "").replace("\r", "").replace("\n", "")
    return _s3().generate_presigned_url(
        "get_object",
        Params={
            "Bucket": settings.FILES_S3_BUCKET,
            "Key": key,
            "ResponseContentDisposition": f'{disposition}; filename="{safe}"',
            "ResponseContentType": mime,
        },
        ExpiresIn=ttl,
    )


# ── local ───────────────────────────────────────────────────────────────────────
def local_write(key: str, chunks, limit: int) -> tuple[int, str]:
    """Stream `chunks` to disk. Returns (size, sha256). Raises ValueError past `limit` bytes."""
    path = local_path(key)
    path.parent.mkdir(parents=True, exist_ok=True)
    digest, size = hashlib.sha256(), 0
    try:
        with open(path, "wb") as fh:
            for chunk in chunks:
                size += len(chunk)
                if size > limit:
                    raise ValueError("too large")
                digest.update(chunk)
                fh.write(chunk)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return size, digest.hexdigest()


def put_bytes(key: str, data: bytes, mime: str, backend: str) -> None:
    """Store a file the platform itself made (for example a signed contract PDF)."""
    if backend == "s3":
        _s3().put_object(Bucket=settings.FILES_S3_BUCKET, Key=key, Body=data, ContentType=mime)
        return
    path = local_path(key)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def local_head_bytes(key: str, n: int = 8192) -> bytes:
    with open(local_path(key), "rb") as fh:
        return fh.read(n)


def local_iter_chunks(key: str, n: int = 65536):
    with open(local_path(key), "rb") as fh:
        while chunk := fh.read(n):
            yield chunk


def local_size(key: str) -> int:
    return os.path.getsize(local_path(key))


def local_exists(key: str) -> bool:
    return os.path.exists(local_path(key))


def local_delete(key: str) -> None:
    local_path(key).unlink(missing_ok=True)
