"""Phase 9 — LegalEntityConfig model, resolver, and publication guard."""

from __future__ import annotations

import pytest

from apps.legal.models import LegalEntityConfig
from apps.legal.services import (
    can_publish_final_legal_content,
    get_legal_entity_config,
    legal_config_status,
)

pytestmark = pytest.mark.django_db


def test_get_config_creates_singleton_when_absent():
    assert LegalEntityConfig.objects.count() == 0
    config = get_legal_entity_config()
    assert config.pk is not None
    # Idempotent: calling again returns the same row, does not create a second.
    again = get_legal_entity_config()
    assert again.pk == config.pk
    assert LegalEntityConfig.objects.count() == 1


def test_empty_config_reports_all_required_fields_missing():
    config = get_legal_entity_config()
    missing = config.missing_required_fields()
    for field in LegalEntityConfig.REQUIRED_FIELDS_FOR_PUBLICATION:
        assert field in missing
    assert config.is_config_complete() is False


def test_dpo_fields_required_only_when_applicable():
    config = get_legal_entity_config()
    config.dpo_applicable = False
    assert "dpo_name" not in config.missing_required_fields()
    config.dpo_applicable = True
    missing = config.missing_required_fields()
    assert "dpo_name" in missing and "dpo_email" in missing


def test_complete_config_clears_missing_fields():
    config = get_legal_entity_config()
    config.legal_entity_name = "USAM Example LLC"
    config.site_name = "USAM"
    config.site_url = "https://freelancing-platform.usamif.com"
    config.registered_address = "123 Example St, Cairo"
    config.legal_contact_email = "legal@example.com"
    config.privacy_contact_email = "privacy@example.com"
    config.governing_law = "Arab Republic of Egypt"
    config.primary_jurisdiction = "EG"
    config.save()
    assert config.missing_required_fields() == []
    assert config.is_config_complete() is True


def test_publication_gate_requires_complete_and_published():
    config = get_legal_entity_config()
    # Incomplete + unpublished → cannot publish final content.
    assert can_publish_final_legal_content() is False

    config.legal_entity_name = "USAM Example LLC"
    config.site_name = "USAM"
    config.site_url = "https://freelancing-platform.usamif.com"
    config.registered_address = "123 Example St, Cairo"
    config.legal_contact_email = "legal@example.com"
    config.privacy_contact_email = "privacy@example.com"
    config.governing_law = "Arab Republic of Egypt"
    config.primary_jurisdiction = "EG"
    config.save()
    # Complete but not published → still gated.
    assert can_publish_final_legal_content() is False

    config.is_published = True
    config.save()
    assert can_publish_final_legal_content() is True


def test_status_report_shape():
    status = legal_config_status()
    assert set(status) == {"is_published", "is_config_complete", "missing_required_fields"}
    assert status["is_config_complete"] is False
    assert status["is_published"] is False
