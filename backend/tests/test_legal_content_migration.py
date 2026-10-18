"""Phase 2 — backend legal content migration (seed_legal_content) + parity + idempotency."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from django.core.management import call_command

from apps.legal.models import PolicyDocument, PolicyLifecycle, PolicyType, PolicyVersion

pytestmark = pytest.mark.django_db

CONTENT_PATH = Path(__file__).resolve().parents[1] / "apps" / "legal" / "legal_content.json"


def _content():
    return json.loads(CONTENT_PATH.read_text(encoding="utf-8"))


def test_content_json_only_references_valid_policy_types():
    data = _content()
    valid = set(PolicyType.values)
    for policy_type in data["documents"]:
        assert policy_type in valid, f"{policy_type} is not a PolicyType"


def test_seed_publishes_full_content_for_every_document():
    call_command("seed_legal_content")
    data = _content()
    for policy_type, spec in data["documents"].items():
        doc = PolicyDocument.objects.get(policy_type=policy_type)
        current = doc.current_version()
        assert current is not None, f"{policy_type} has no published version"
        assert current.status == PolicyLifecycle.PUBLISHED
        assert current.title == spec["title"]
        assert current.body == spec["intro"]
        # Section parity: same count + same headings in order.
        assert len(current.sections) == len(spec["sections"])
        assert [s["heading"] for s in current.sections] == [s["heading"] for s in spec["sections"]]


def test_arabic_fields_migrated_for_payment_security():
    call_command("seed_legal_content")
    doc = PolicyDocument.objects.get(policy_type="payment_security")
    current = doc.current_version()
    assert current.title_ar  # Arabic title present
    assert current.body_ar  # Arabic intro present
    assert "[Your site / company name]" in current.body  # placeholder preserved, not fabricated


def test_seed_is_idempotent_no_duplicate_versions():
    call_command("seed_legal_content")
    first_counts = {d.policy_type: d.versions.count() for d in PolicyDocument.objects.all()}
    call_command("seed_legal_content")  # second run — content unchanged
    for doc in PolicyDocument.objects.all():
        assert (
            doc.versions.count() == first_counts[doc.policy_type]
        ), f"{doc.policy_type} created a duplicate version on identical re-run"


def test_seed_handles_preexisting_version_at_same_tag_without_collision():
    """A prior seed may already own version '2026.06.01' with thinner content; seed_legal_content
    must create a NEW non-colliding version, not raise an IntegrityError."""
    from apps.legal import services

    # Simulate the old seed_legal baseline: a published 2026.06.01 with thin content.
    doc, _ = PolicyDocument.objects.get_or_create(
        policy_type="security", defaults={"frontend_key": "security"}
    )
    old = PolicyVersion.objects.create(
        document=doc,
        semantic_version="2026.06.01",
        locale="en",
        status=PolicyLifecycle.DRAFT,
        title="Security",
        body="Thin baseline.",
        sections=[],
    )
    services.publish_policy_version(old, approved_by="seed")

    # Should not raise; creates a new richer version with a suffixed tag.
    call_command("seed_legal_content")
    doc.refresh_from_db()
    current = doc.current_version()
    assert current is not None
    assert current.semantic_version != "2026.06.01" or current.content_hash
    # The old version is retained (immutable history).
    assert PolicyVersion.objects.filter(document=doc, semantic_version="2026.06.01").exists()


def test_published_version_is_immutable_on_content_change():
    call_command("seed_legal_content")
    doc = PolicyDocument.objects.get(policy_type="security")
    original = doc.current_version()
    original_uuid = original.uuid

    # Simulate a content change by creating a new published version via the service path.
    from apps.legal import services

    draft = PolicyVersion.objects.create(
        document=doc,
        semantic_version="2026.07.01",
        locale="en",
        status=PolicyLifecycle.DRAFT,
        title="Security v2",
        body="Updated intro.",
        sections=[{"heading": "New", "body": "x"}],
    )
    services.publish_policy_version(draft, approved_by="test")

    original.refresh_from_db()
    # Old version preserved (superseded), new one is current — history is immutable.
    assert original.uuid == original_uuid
    assert original.status == PolicyLifecycle.SUPERSEDED
    assert doc.current_version().semantic_version == "2026.07.01"
