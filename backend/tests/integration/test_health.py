"""Health endpoints + envelope shape on a public endpoint."""

import pytest

pytestmark = pytest.mark.integration


def test_liveness(api_client):
    resp = api_client.get("/api/v1/health/live/")
    assert resp.status_code == 200
    body = resp.json()
    # Enveloped by the core renderer.
    assert body["success"] is True
    assert body["data"]["status"] == "live"
    assert body["errors"] is None


def test_readiness(db, api_client):
    resp = api_client.get("/api/v1/health/ready/")
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert body["data"]["status"] == "ready"
    assert body["data"]["checks"]["database"] == "ok"


def test_request_id_header_present(api_client):
    resp = api_client.get("/api/v1/health/live/")
    assert resp.headers.get("X-Request-ID")
