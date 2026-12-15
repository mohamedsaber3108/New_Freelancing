"""
Export artifact storage abstraction (Phase 14).

Decouples WHERE an export package is stored from the export workflow. Two adapters:

  InlineStorageProvider  — stores the serialized JSON in ExportArtifact.payload (DB). Safe default,
                           works everywhere, suitable for the small per-user exports we generate.
  S3StorageProvider      — stores the object in an S3-compatible bucket and keeps only a key in
                           ExportArtifact.storage_reference. ACTIVATED ONLY when object-store
                           settings AND credentials are present; otherwise it is unavailable and
                           the system transparently uses inline storage (never blocks a valid
                           small export because S3 is absent).

Credentials are NEVER fabricated. If S3 settings are partially configured, the resolver reports
the external blocker and falls back to inline rather than failing.

Selection:
  settings.EXPORT_STORAGE_BACKEND = "inline" (default) | "s3"
  For "s3", also requires EXPORT_S3_BUCKET and working boto3 credentials (env/instance role).
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from django.conf import settings


@dataclass
class StoredObject:
    """Result of a put(): the reference to persist on the artifact, plus the inline payload."""

    storage_reference: str
    inline_payload: dict  # {} for external stores; the data dict for inline storage.


class ExportStorageProvider:
    """Interface for export-artifact storage backends."""

    name = "base"

    def available(self) -> bool:  # pragma: no cover - overridden
        return False

    def put(self, key: str, payload: dict) -> StoredObject:  # pragma: no cover - overridden
        raise NotImplementedError

    def get(self, artifact) -> dict:  # pragma: no cover - overridden
        raise NotImplementedError

    def delete(self, artifact) -> None:  # pragma: no cover - overridden
        raise NotImplementedError


class InlineStorageProvider(ExportStorageProvider):
    """Default: payload lives in the DB row. Always available."""

    name = "inline"

    def available(self) -> bool:
        return True

    def put(self, key: str, payload: dict) -> StoredObject:
        return StoredObject(storage_reference=f"inline:{key}", inline_payload=payload)

    def get(self, artifact) -> dict:
        return artifact.payload or {}

    def delete(self, artifact) -> None:
        if artifact.payload:
            artifact.payload = {}
            artifact.save(update_fields=["payload", "updated_at"])


class S3StorageProvider(ExportStorageProvider):
    """
    S3-compatible object storage. Keeps only the object key on the artifact; no inline payload.
    Only usable when a bucket is configured and boto3 can resolve credentials.
    """

    name = "s3"

    def __init__(self) -> None:
        self._bucket = getattr(settings, "EXPORT_S3_BUCKET", "") or ""
        self._prefix = getattr(settings, "EXPORT_S3_PREFIX", "exports/") or "exports/"

    def _client(self):
        import boto3  # imported lazily; only needed when S3 is actually used

        from apps.engine.breaker import guarded

        return guarded(boto3.client("s3"), "s3")

    def available(self) -> bool:
        if not self._bucket:
            return False
        try:
            import boto3  # noqa: F401
        except Exception:  # noqa: BLE001 - boto3 not installed → not available
            return False
        try:
            # Credentials must resolve (env/instance role). No creds → not available.
            import botocore.session

            creds = botocore.session.get_session().get_credentials()
            return creds is not None
        except Exception:  # noqa: BLE001
            return False

    def _object_key(self, key: str) -> str:
        return f"{self._prefix}{key}.json"

    def put(self, key: str, payload: dict) -> StoredObject:
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        object_key = self._object_key(key)
        self._client().put_object(
            Bucket=self._bucket,
            Key=object_key,
            Body=body,
            ContentType="application/json",
            ServerSideEncryption="AES256",
        )
        # External store: no inline payload retained in the DB.
        return StoredObject(
            storage_reference=f"s3://{self._bucket}/{object_key}", inline_payload={}
        )

    def get(self, artifact) -> dict:
        ref = artifact.storage_reference or ""
        if not ref.startswith("s3://"):
            return artifact.payload or {}
        _, _, rest = ref.partition("s3://")
        bucket, _, object_key = rest.partition("/")
        obj = self._client().get_object(Bucket=bucket, Key=object_key)
        return json.loads(obj["Body"].read().decode("utf-8"))

    def delete(self, artifact) -> None:
        ref = artifact.storage_reference or ""
        if not ref.startswith("s3://"):
            return
        _, _, rest = ref.partition("s3://")
        bucket, _, object_key = rest.partition("/")
        try:
            self._client().delete_object(Bucket=bucket, Key=object_key)
        except Exception:  # noqa: BLE001 - best effort; expiry still marks the row
            pass


def get_export_storage() -> ExportStorageProvider:
    """
    Resolve the active provider. Honors settings.EXPORT_STORAGE_BACKEND but SAFELY falls back to
    inline when the requested external store is not actually available (missing bucket/creds), so
    a valid export never fails because object storage is only partially configured.
    """
    backend = (getattr(settings, "EXPORT_STORAGE_BACKEND", "inline") or "inline").lower()
    if backend == "s3":
        provider = S3StorageProvider()
        if provider.available():
            return provider
        # Partial/absent S3 config → external blocker; fall back to inline (never block exports).
    return InlineStorageProvider()


def export_storage_status() -> dict:
    """Report the configured vs. effective storage backend (for diagnostics/registers)."""
    requested = (getattr(settings, "EXPORT_STORAGE_BACKEND", "inline") or "inline").lower()
    effective = get_export_storage().name
    return {
        "requested": requested,
        "effective": effective,
        "external_blocked": requested == "s3" and effective != "s3",
    }
