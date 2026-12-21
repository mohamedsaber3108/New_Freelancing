"""A value that does not fit its column is a 500 on PostgreSQL and passes silently on SQLite.

SQLite does not enforce `max_length`, so these checks read the model definitions instead of
depending on the database:
1. every `CharField` default and every `choices` value fits `max_length`;
2. the status and code constants that code writes into free-text columns fit them.
"""

import uuid

import pytest
from django.apps import apps
from django.db import models

from apps.engagement.models import ContractRecord, ContractStatus, ProjectRisk


def _char_fields():
    for model in apps.get_models():
        for field in model._meta.concrete_fields:
            if isinstance(field, models.CharField) and field.max_length:
                yield model, field


def test_every_char_field_default_and_choice_fits_its_max_length():
    too_long = []
    for model, field in _char_fields():
        label = f"{model._meta.label}.{field.name} (max {field.max_length})"
        default = field.default
        if isinstance(default, str) and len(default) > field.max_length:
            too_long.append(f"{label}: default {default!r}")
        for value, _ in field.choices or []:
            if isinstance(value, str) and len(value) > field.max_length:
                too_long.append(f"{label}: choice {value!r}")
    assert too_long == []


def test_every_contract_status_fits_the_column():
    limit = ContractRecord._meta.get_field("status").max_length
    assert max(len(v) for v in ContractStatus.values) <= limit


def test_every_project_risk_code_fits_the_column():
    from apps.engagement import monitoring

    limit = ProjectRisk._meta.get_field("code").max_length
    rules = set(monitoring._TEXT)
    assert rules, "the monitor has no rules"
    sample = str(uuid.uuid4())
    for rule in rules:
        assert len(f"{rule}:{sample}") <= limit, rule


@pytest.mark.django_db
def test_a_signing_status_is_stored_without_truncation():
    from tests.factories import UserFactory

    c = ContractRecord.objects.create(
        owner_user=UserFactory(),
        reference="R-LEN",
        title="t",
        status=ContractStatus.PENDING_SIGNATURES,
    )
    c.refresh_from_db()
    assert c.status == "pending_signatures"
