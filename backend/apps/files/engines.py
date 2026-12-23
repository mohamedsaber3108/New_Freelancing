"""Engines for apps.files. Imported by FilesConfig.ready so they register at start-up."""

from __future__ import annotations

from apps.engine.registry import register


@register(
    "files.scan",
    queue="default",
    timeout_s=300,
    max_retries=3,
    budget="none",
    idem_key_fn=lambda p: p["file_uuid"],
)
def scan(payload: dict) -> dict:
    from . import services

    f = services.run_scan(payload["file_uuid"])
    if f.scan_status == "pending":  # the scanner reported an error; raise so the engine retries
        raise RuntimeError(f"scan not completed: {f.scan_detail}")
    return {"scan_status": f.scan_status}
