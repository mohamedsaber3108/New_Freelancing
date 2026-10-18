"""
Phase 2 — migrate full legal display content into the backend as the source of truth.

Reads the canonical `apps/legal/legal_content.json` (faithfully transcribed from the frontend
`legalDocuments`) and publishes each document's full structured content (title, intro, ordered
sections, EN + AR where available) as a PolicyVersion. The backend becomes authoritative for the
displayed policy TEXT, not only versioning/acceptance.

Safety:
  - Idempotent + immutable-history preserving: only creates a NEW published version when the
    content hash differs from the current published version (never edits published rows in place).
  - Preserves review/configuration flags (requires_legal_review); never fabricates company/DPO
    values — placeholders such as "[Your site / company name]" are migrated verbatim and remain
    review-pending until LegalEntityConfig is complete and published.

Run:  python manage.py seed_legal_content
Safe to run repeatedly.
"""

from __future__ import annotations

import json
from pathlib import Path

from django.core.management.base import BaseCommand

from apps.legal import services
from apps.legal.models import PolicyDocument, PolicyLifecycle, PolicyType, PolicyVersion

CONTENT_PATH = Path(__file__).resolve().parents[2] / "legal_content.json"


class Command(BaseCommand):
    help = "Publish full legal display content from legal_content.json into backend PolicyVersions."

    def handle(self, *args, **options):
        data = json.loads(CONTENT_PATH.read_text(encoding="utf-8"))
        version_tag = data["version"]
        updated_label = data["effective"]
        docs = data["documents"]

        valid_types = set(PolicyType.values)
        published = 0
        skipped_same = 0

        for policy_type, spec in docs.items():
            if policy_type not in valid_types:
                self.stderr.write(self.style.WARNING(f"Unknown policy_type '{policy_type}' — skip"))
                continue

            doc, _ = PolicyDocument.objects.get_or_create(
                policy_type=policy_type,
                defaults={
                    "frontend_key": spec.get("frontend_key", ""),
                    "requires_legal_review": spec.get("requires_legal_review", True),
                },
            )
            # Keep metadata current without touching published versions.
            fk = spec.get("frontend_key", doc.frontend_key)
            review = spec.get("requires_legal_review", doc.requires_legal_review)
            if doc.frontend_key != fk or doc.requires_legal_review != review:
                doc.frontend_key = fk
                doc.requires_legal_review = review
                doc.save(update_fields=["frontend_key", "requires_legal_review", "updated_at"])

            title = spec.get("title", "")
            intro = spec.get("intro", "")
            sections = spec.get("sections", [])
            # Content hash over the full displayed payload so re-runs are idempotent.
            payload_body = json.dumps(
                {"intro": intro, "sections": sections}, ensure_ascii=False, sort_keys=True
            )
            new_hash = services.content_hash(title, payload_body)

            current = doc.current_version()
            if current and current.content_hash == new_hash:
                skipped_same += 1
                continue

            # Choose a semantic_version that does NOT collide with an existing row for this
            # (document, jurisdiction="", locale="en"). A prior seed may already own `version_tag`
            # with different (thinner) content; bump with a short content-hash suffix so we create
            # a NEW immutable version rather than violating the unique constraint.
            seed_version = version_tag
            if PolicyVersion.objects.filter(
                document=doc, semantic_version=seed_version, jurisdiction="", locale="en"
            ).exists():
                seed_version = f"{version_tag}+c{new_hash[:8]}"
            # Still exists (idempotent re-run after a prior content migration)? skip.
            if PolicyVersion.objects.filter(
                document=doc, semantic_version=seed_version, jurisdiction="", locale="en"
            ).exists():
                skipped_same += 1
                continue

            draft = PolicyVersion.objects.create(
                document=doc,
                semantic_version=seed_version,
                locale="en",
                status=PolicyLifecycle.DRAFT,
                title=title,
                title_ar=spec.get("title_ar", ""),
                body=intro,
                body_ar=spec.get("intro_ar", ""),
                sections=sections,
                updated_label=updated_label,
                change_summary="Full display content migrated from frontend (Phase 2).",
            )
            # publish_policy_version computes content_hash from (title, body); override so the hash
            # reflects the full displayed payload (used for idempotency on re-run).
            services.publish_policy_version(draft, approved_by="seed_legal_content")
            draft.content_hash = new_hash
            draft.save(update_fields=["content_hash", "updated_at"])
            published += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Legal content migration: {published} version(s) published, "
                f"{skipped_same} unchanged, {PolicyDocument.objects.count()} documents total."
            )
        )
