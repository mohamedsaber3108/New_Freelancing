"""Spec 07 task 9: uploads, limits, scan, signed downloads, permissions."""

import hashlib
from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.engine import runner
from apps.files import policy, scanning, services, storage
from apps.files.models import ScanStatus, StoredFile, UploadStatus
from apps.platform.models import Conversation
from tests.factories import UserFactory

pytestmark = pytest.mark.integration

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
PDF = b"%PDF-1.7\n" + b"x" * 64


@pytest.fixture(autouse=True)
def _private_root(settings, tmp_path):
    settings.MEDIA_ROOT = str(tmp_path)
    settings.FILES_BACKEND = "local"
    from django.core.cache import cache

    cache.clear()


def auth(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def start(user, name="a.png", size=len(PNG), scope="document", **extra):
    body = {"name": name, "size": size, "mime": "image/png", "scope": scope, **extra}
    return auth(user).post("/api/v1/files/uploads", body, format="json")


def upload(user, data=PNG, name="a.png", scope="document", **extra):
    r = start(user, name, len(data), scope, **extra)
    assert r.status_code == 201, r.content
    d = r.json()["data"]
    put = auth(user).generic("PUT", d["uploadUrl"], data, content_type="application/octet-stream")
    assert put.status_code == 200, put.content
    done = auth(user).post(f"/api/v1/files/uploads/{d['id']}/complete", {}, format="json")
    return d["id"], done


# ── policy ──────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    "scope, name, size, ok",
    [
        ("document", "a.png", 20 * policy.MB, True),
        ("document", "a.png", 20 * policy.MB + 1, False),  # image limit 20 MB
        ("document", "a.pdf", 100 * policy.MB, True),
        ("document", "a.pdf", 100 * policy.MB + 1, False),  # document limit 100 MB
        ("deliverable", "a.zip", 2 * policy.GB, True),
        ("deliverable", "a.zip", 2 * policy.GB + 1, False),  # deliverable limit 2 GB
        ("deliverable", "design.psd", 5, True),
        ("document", "design.psd", 5, False),  # not on the allow-list
        ("document", "a.png", 0, False),
        ("deliverable", "setup.exe", 5, False),
        ("deliverable", "run.SH", 5, False),
        ("message", "a.svg", 5, False),
        ("deliverable", "logo.svg", 5, True),  # allowed, but never rendered inline
        ("nope", "a.png", 5, False),
    ],
)
def test_type_and_size_rules(scope, name, size, ok):
    if ok:
        policy.check_upload(scope, name, size)
    else:
        with pytest.raises(policy.UploadRejected):
            policy.check_upload(scope, name, size)


def test_only_raster_images_and_pdf_may_render_inline():
    assert policy.disposition_for("image/png", "a.png", True) == "inline"
    assert policy.disposition_for("application/pdf", "a.pdf", True) == "inline"
    assert policy.disposition_for("image/png", "a.png", False) == "attachment"
    assert policy.disposition_for("image/svg+xml", "a.svg", True) == "attachment"
    assert policy.disposition_for("text/html", "a.html", True) == "attachment"
    assert policy.disposition_for("image/png", "a.svg", True) == "attachment"


def test_start_rejects_bad_requests(db):
    u = UserFactory()
    assert start(u, "setup.exe", 5).status_code == 400
    assert start(u, "a.png", 0).status_code == 400
    assert start(u, "a.png", "5").status_code == 400
    assert auth(u).post("/api/v1/files/uploads", ["x"], format="json").status_code == 400
    assert APIClient().post("/api/v1/files/uploads", {}).status_code == 401


# ── local flow ──────────────────────────────────────────────────────────────────
def test_local_upload_scan_and_signed_download(db):
    u = UserFactory()
    fid, done = upload(u)
    d = done.json()["data"]
    assert d["scanStatus"] == "clean" and d["size"] == len(PNG) and d["mime"] == "image/png"
    f = StoredFile.objects.get(uuid=fid)
    assert f.sha256 == hashlib.sha256(PNG).hexdigest()
    assert "a.png" not in f.key  # random key, never the user's name
    link = auth(u).get(f"/api/v1/files/{fid}/download").json()["data"]
    assert link["disposition"] == "attachment" and link["expiresIn"] == 300
    got = APIClient().get(link["url"])  # the signature is the credential
    assert got.status_code == 200 and b"".join(got.streaming_content) == PNG
    assert got["Content-Disposition"].startswith("attachment")
    assert got["X-Content-Type-Options"] == "nosniff"
    inline = auth(u).get(f"/api/v1/files/{fid}/download", {"inline": "1"}).json()["data"]
    assert APIClient().get(inline["url"])["Content-Disposition"].startswith("inline")


def test_signed_link_expires_and_cannot_be_forged(db, settings):
    u = UserFactory()
    fid, _ = upload(u)
    url = auth(u).get(f"/api/v1/files/{fid}/download").json()["data"]["url"]
    assert APIClient().get(url + "x").status_code == 403
    settings.FILES_DOWNLOAD_TTL_S = -1
    assert APIClient().get(url).status_code == 403


def test_size_must_match_what_was_declared(db):
    u = UserFactory()
    d = start(u, "a.png", len(PNG) + 10).json()["data"]
    auth(u).generic("PUT", d["uploadUrl"], PNG, content_type="application/octet-stream")
    r = auth(u).post(f"/api/v1/files/uploads/{d['id']}/complete", {}, format="json")
    assert r.status_code == 400
    assert StoredFile.objects.get(uuid=d["id"]).status == UploadStatus.ABORTED
    d2 = start(u, "a.png", 10).json()["data"]
    big = auth(u).generic("PUT", d2["uploadUrl"], PNG, content_type="application/octet-stream")
    assert big.status_code == 413  # more bytes than declared


def test_complete_without_content_and_twice_are_refused(db):
    u = UserFactory()
    d = start(u).json()["data"]
    assert (
        auth(u).post(f"/api/v1/files/uploads/{d['id']}/complete", {}, format="json").status_code
        == 400
    )
    fid, done = upload(u)
    again = auth(u).post(f"/api/v1/files/uploads/{fid}/complete", {}, format="json")
    assert again.status_code == 409


def test_another_user_cannot_touch_my_upload_or_download_it(db):
    owner, other = UserFactory(), UserFactory()
    d = start(owner).json()["data"]
    assert auth(other).generic("PUT", d["uploadUrl"], PNG).status_code == 404
    assert (
        auth(other).post(f"/api/v1/files/uploads/{d['id']}/complete", {}, format="json").status_code
        == 404
    )
    fid, _ = upload(owner)
    assert auth(other).get(f"/api/v1/files/{fid}/download").status_code == 404
    assert APIClient().get(f"/api/v1/files/{fid}/download").status_code == 401


def test_scan_blocks_executables_and_mismatched_content(db):
    u = UserFactory()
    fid, done = upload(u, data=b"MZ\x90\x00" + b"\x00" * 64, name="photo.png")
    assert done.json()["data"]["scanStatus"] == "blocked"
    r = auth(u).get(f"/api/v1/files/{fid}/download")
    assert r.status_code == 403
    _, fake_pdf = upload(u, data=PNG, name="doc.pdf")
    assert fake_pdf.json()["data"]["scanStatus"] == "blocked"
    _, script = upload(u, data=b"#!/bin/sh\necho hi\n", name="notes.txt")
    assert script.json()["data"]["scanStatus"] == "blocked"
    _, ok = upload(u, data=PDF, name="doc.pdf")
    assert ok.json()["data"]["scanStatus"] == "clean"


def test_a_pending_file_cannot_be_downloaded_yet(db):
    u = UserFactory()
    fid, _ = upload(u)
    StoredFile.objects.filter(uuid=fid).update(scan_status=ScanStatus.PENDING)
    assert auth(u).get(f"/api/v1/files/{fid}/download").status_code == 409


class Always(scanning.Scanner):
    def scan(self, stored, head):
        return scanning.ScanResult("blocked", "", "found something")


def test_scanner_is_swappable(db, settings):
    settings.FILES_SCANNER = f"{__name__}.Always"
    _, done = upload(UserFactory())
    assert done.json()["data"]["scanStatus"] == "blocked"


def test_scan_engine_is_registered_and_idempotent(db):
    from apps.engine import registry

    spec = registry.get("files.scan")
    assert spec.queue == "default"
    u = UserFactory()
    fid, _ = upload(u)
    StoredFile.objects.filter(uuid=fid).update(scan_status=ScanStatus.PENDING)
    run = runner.execute("files.scan", {"file_uuid": fid})
    assert run.status == "succeeded"
    assert StoredFile.objects.get(uuid=fid).scan_status == ScanStatus.CLEAN


# ── permissions by scope ────────────────────────────────────────────────────────
def test_message_files_open_for_conversation_members_only(db):
    a, b, outsider = UserFactory(), UserFactory(), UserFactory()
    c = Conversation.objects.create(title="T")
    c.members.set([a, b])
    fid, _ = upload(a, scope="message", contextId=str(c.uuid))
    assert auth(b).get(f"/api/v1/files/{fid}/download").status_code == 200
    assert auth(outsider).get(f"/api/v1/files/{fid}/download").status_code == 404
    # nobody can attach a file to a conversation they are not in
    assert start(outsider, scope="message", contextId=str(c.uuid)).status_code == 404


def test_attach_a_file_to_a_message(db):
    from apps.platform import messaging

    a, b = UserFactory(), UserFactory()
    c = Conversation.objects.create(title="T")
    c.members.set([a, b])
    fid, _ = upload(a, scope="message", contextId=str(c.uuid))
    out = messaging.post(c, a, "", attachments=[fid])
    assert out["kind"] == "file" and out["payload"]["files"][0]["id"] == fid
    # a file of mine from another place, or someone else's file, cannot be attached
    other_fid, _ = upload(b, scope="message", contextId=str(c.uuid))
    with pytest.raises(messaging.MessageError):
        messaging.post(c, a, "x", attachments=[other_fid])
    plain_fid, _ = upload(a)
    with pytest.raises(messaging.MessageError):
        messaging.post(c, a, "x", attachments=[plain_fid])
    r = auth(a).post(
        f"/api/v1/platform/thread/{c.uuid}", {"body": "", "attachments": [fid]}, format="json"
    )
    assert r.status_code == 201 and r.json()["data"]["payload"]["files"]


def test_deliverable_files_open_for_the_project_parties(db):
    from apps.engagement.models import Project
    from apps.talent.models import Provider

    client, freelancer, outsider = UserFactory(), UserFactory(), UserFactory()
    prov = Provider.objects.create(owner_user=freelancer, name="F", provider_type="freelancer")
    project = Project.objects.create(reference="P", name="J", client_user=client, provider=prov)
    fid, _ = upload(
        freelancer,
        name="out.zip",
        data=b"PK\x03\x04" + b"0" * 30,
        scope="deliverable",
        contextId=str(project.uuid),
    )
    assert auth(client).get(f"/api/v1/files/{fid}/download").status_code == 200
    assert auth(outsider).get(f"/api/v1/files/{fid}/download").status_code == 404
    assert (
        start(outsider, "x.zip", 5, "deliverable", contextId=str(project.uuid)).status_code == 404
    )


def test_portfolio_files_are_private_to_the_owner(db):
    a, b = UserFactory(), UserFactory()
    fid, _ = upload(a, scope="portfolio")
    assert auth(b).get(f"/api/v1/files/{fid}/download").status_code == 404


# ── S3 (a fake client; no network) ──────────────────────────────────────────────
class FakeS3:
    def __init__(self, size):
        self.size, self.calls = size, []

    def create_multipart_upload(self, **kw):
        self.calls.append(("create", kw))
        return {"UploadId": "U1"}

    def generate_presigned_url(self, op, Params, ExpiresIn):
        self.calls.append((op, Params))
        return f"https://s3.test/{Params['Key']}?op={op}&n={Params.get('PartNumber', '')}&exp={ExpiresIn}"

    def complete_multipart_upload(self, **kw):
        self.calls.append(("complete", kw))

    def head_object(self, **kw):
        return {"ContentLength": self.size}

    def get_object(self, **kw):
        class B:
            def read(self_inner):
                return PDF

        return {"Body": B()}

    def delete_object(self, **kw):
        self.calls.append(("delete", kw))


@pytest.fixture
def s3(settings, monkeypatch):
    settings.FILES_BACKEND, settings.FILES_S3_BUCKET = "s3", "usam-test"
    fake = FakeS3(size=40 * policy.MB)
    monkeypatch.setattr(storage, "_s3", lambda: fake)
    return fake


def test_s3_returns_presigned_multipart_parts_and_completes(db, s3):
    u = UserFactory()
    size = 40 * policy.MB
    r = start(u, "big.pdf", size, "document")
    d = r.json()["data"]
    assert d["backend"] == "s3" and d["partSize"] == 16 * policy.MB
    assert [p["number"] for p in d["parts"]] == [1, 2, 3]  # 16 + 16 + 8 MB
    assert all(p["url"].startswith("https://s3.test/uploads/") for p in d["parts"])
    done = auth(u).post(
        f"/api/v1/files/uploads/{d['id']}/complete",
        {"parts": [{"number": n, "etag": f"e{n}"} for n in (1, 2, 3)], "sha256": "AB" * 32},
        format="json",
    )
    assert done.status_code == 200
    assert "complete" in [c[0] for c in s3.calls]
    f = StoredFile.objects.get(uuid=d["id"])
    assert f.status == UploadStatus.READY and f.sha256 == "ab" * 32
    # S3 files are scanned by the engine, not in the request
    assert f.scan_status in (ScanStatus.PENDING, ScanStatus.CLEAN)
    runner.execute("files.scan", {"file_uuid": d["id"]})
    link = auth(u).get(f"/api/v1/files/{d['id']}/download").json()["data"]
    assert link["url"].startswith("https://s3.test/") and "exp=300" in link["url"]


def test_s3_size_mismatch_deletes_the_object(db, s3):
    u = UserFactory()
    s3.size = 1
    d = start(u, "big.pdf", 40 * policy.MB, "document").json()["data"]
    r = auth(u).post(
        f"/api/v1/files/uploads/{d['id']}/complete",
        {"parts": [{"number": 1, "etag": "e"}]},
        format="json",
    )
    assert r.status_code == 400 and any(c[0] == "delete" for c in s3.calls)


def test_s3_complete_needs_parts(db, s3):
    u = UserFactory()
    d = start(u, "big.pdf", 40 * policy.MB, "document").json()["data"]
    assert (
        auth(u).post(f"/api/v1/files/uploads/{d['id']}/complete", {}, format="json").status_code
        == 400
    )
    bad = auth(u).post(
        f"/api/v1/files/uploads/{d['id']}/complete", {"parts": [{"number": "1"}]}, format="json"
    )
    assert bad.status_code == 400


def test_local_uploads_are_capped_by_max_upload_size(db, settings):
    settings.MAX_UPLOAD_SIZE_MB = 1
    r = start(UserFactory(), "big.pdf", 2 * policy.MB, "document")
    assert r.status_code == 400 and "limited" in r.json()["message"].lower() + str(r.json())
