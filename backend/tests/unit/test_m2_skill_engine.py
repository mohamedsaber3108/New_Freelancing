"""M2 unit: skill normalization, confidence scoring, recency decay, capacity states."""
from datetime import date, timedelta

import pytest

pytestmark = pytest.mark.unit


@pytest.mark.django_db
def test_skill_normalization_via_alias():
    from django.core.management import call_command

    from apps.skills.models import normalize_skill

    call_command("seed_taxonomy")
    # Alias resolves to canonical skill.
    assert normalize_skill("ReactJS").name == "React"
    assert normalize_skill("React.js").name == "React"
    assert normalize_skill("react").name == "React"  # case-insensitive
    assert normalize_skill("Totally Unknown Skill") is None


def test_recency_factor_decay():
    from apps.talent.scoring import recency_factor

    today = date(2026, 1, 1)
    assert recency_factor(date(2025, 6, 1), today) == 1.0        # within a year
    assert recency_factor(date(2024, 6, 1), today) == 0.85       # ~1.5y
    assert recency_factor(date(2020, 1, 1), today) == 0.45       # very old
    assert recency_factor(None, today) == 0.6                    # unknown


@pytest.mark.django_db
def test_confidence_increases_with_verified_evidence():
    from django.core.management import call_command

    from apps.skills.models import Skill
    from apps.talent.models import Provider, ProviderSkill, SkillEvidence
    from apps.talent.scoring import compute_confidence
    from tests.factories import UserFactory

    call_command("seed_taxonomy")
    p = Provider.objects.create(owner_user=UserFactory(), provider_type="freelancer",
                                slug="c-test", name="C Test")
    ps = ProviderSkill.objects.create(provider=p, skill=Skill.objects.get(name="Python"),
                                      level="working", last_used=date.today())
    base = compute_confidence(ps)
    SkillEvidence.objects.create(provider_skill=ps, evidence_type="outcome",
                                 label="Verified outcome", strength=0.9, verified=True)
    with_evidence = compute_confidence(ps)
    assert with_evidence > base
    assert 0.0 <= with_evidence <= 1.0


@pytest.mark.django_db
def test_capacity_states_and_overbooking():
    from apps.talent import capacity as cap
    from apps.talent.models import AvailabilityPlan, CapacityCommitment, Provider
    from tests.factories import UserFactory

    p = Provider.objects.create(owner_user=UserFactory(), provider_type="freelancer",
                                slug="cap-test", name="Cap Test")
    AvailabilityPlan.objects.create(provider=p, hours_per_week=40)
    assert cap.capacity_state(p) == cap.AVAILABLE
    CapacityCommitment.objects.create(provider=p, label="Proj A", hours_per_week=20)
    assert cap.capacity_state(p) == cap.TENTATIVE
    assert cap.can_commit(p, 20) is True
    assert cap.can_commit(p, 30) is False   # would exceed 40h/week
    CapacityCommitment.objects.create(provider=p, label="Proj B", hours_per_week=20)
    assert cap.capacity_state(p) == cap.FULLY_BOOKED
    assert cap.remaining_hours(p) == 0
