"""M4 unit: intent classification, extraction, solution router, explainable matching."""

import pytest

from apps.discovery import extraction, matching, router
from apps.discovery.models import Intent

pytestmark = pytest.mark.unit


class TestIntentClassification:
    def test_build_intent(self):
        assert extraction.classify_intent("I want to build a mobile app") == Intent.BUILD

    def test_fix_intent(self):
        assert extraction.classify_intent("my checkout is broken, need a fix") == Intent.FIX

    def test_consultation_intent(self):
        assert (
            extraction.classify_intent("I need expert advice on architecture")
            == Intent.GET_CONSULTATION
        )

    def test_team_intent(self):
        assert extraction.classify_intent("I need a team to deliver this") == Intent.FIND_TEAM

    def test_default_intent_is_find_talent(self):
        assert extraction.classify_intent("something vague") == Intent.FIND_TALENT


class TestExtraction:
    def test_budget_range(self):
        lo, hi = extraction.extract_budget("budget between $5,000 and $12,000")
        assert lo == 5000.0 and hi == 12000.0

    def test_single_budget_stays_single(self):
        lo, hi = extraction.extract_budget("around $10000")
        assert lo == 10000.0 and hi == 10000.0

    def test_timeline(self):
        assert extraction.extract_timeline("finish in 6 weeks") == "6 weeks"

    def test_priority_speed(self):
        from apps.discovery.models import Priority

        assert extraction.detect_priority("need this ASAP urgent") == Priority.SPEED

    def test_build_brief_shape(self, db):
        brief = extraction.build_brief("Build a Shopify store in 4 weeks, budget $8000")
        for key in (
            "goal",
            "scope",
            "skills",
            "budgetMin",
            "budgetMax",
            "currency",
            "priority",
            "confidence",
            "clarifications",
        ):
            assert key in brief
        assert 0 <= brief["confidence"] <= 100
        assert brief["_intent"] is not None


@pytest.mark.django_db
class TestSolutionRouter:
    def test_route_returns_options_with_recommended(self):
        brief = {"_intent": Intent.BUILD, "skills": ["React"], "budgetMax": 30000}
        options = router.route(brief)
        assert len(options) >= 2
        assert options[0]["recommended"] is True
        assert options[0]["fit"] >= options[-1]["fit"]
        for o in options:
            assert set(o.keys()) == {
                "id",
                "title",
                "summary",
                "fit",
                "estimatedConfidence",
                "why",
                "tradeoffs",
                "priceBand",
                "estimatedCost",
                "estimatedWeeks",
                "bestWhen",
                "recommended",
            }
            # Spec 11: the range comes from real catalog rows, or it is None. With an empty
            # catalog (this test) there is no number at all.
            assert o["estimatedCost"] is None
            assert o["estimatedWeeks"] is None
            assert o["priceBand"] is None

    def test_consultation_intent_recommends_consultation(self):
        options = router.route({"_intent": Intent.GET_CONSULTATION})
        assert options[0]["id"] == "consultation"


@pytest.fixture
def provider_with_skills(db):
    from apps.skills.models import Skill
    from apps.talent.models import ProfileVisibility, Provider, ProviderSkill

    react = Skill.objects.create(key="react", name="React")
    node = Skill.objects.create(key="node", name="Node.js")
    p = Provider.objects.create(
        owner_user=None,
        provider_type="freelancer",
        slug="p1",
        name="Ada Dev",
        headline="Senior full-stack",
        visibility=ProfileVisibility.MARKETPLACE,
        rating=4.8,
        review_count=20,
        completed_projects=40,
        success_rate=95,
        repeat_hire_rate=60,
        availability="available",
        hourly_rate_amount=80,
        currency="USD",
    )
    ProviderSkill.objects.create(provider=p, skill=react)
    ProviderSkill.objects.create(provider=p, skill=node)
    return p


class TestMatchingEngine:
    def test_match_produces_score_confidence_risk_reasons(self, provider_with_skills):
        brief = {"skills": ["React", "Node.js"], "industry": "", "budgetMax": 100}
        result = matching.match_provider(provider_with_skills, brief)
        assert 0 <= result.score <= 100
        assert 0 <= result.confidence <= 100
        assert result.risk_level in ("low", "medium", "high")
        assert isinstance(result.reasons, list) and result.reasons
        for r in result.reasons:
            assert r["type"] in (
                "skill",
                "industry",
                "similar_project",
                "availability",
                "budget",
                "experience",
                "reliability",
            )

    def test_full_skill_match_scores_higher_than_partial(self, provider_with_skills):
        full = matching.match_provider(provider_with_skills, {"skills": ["React", "Node.js"]})
        partial = matching.match_provider(provider_with_skills, {"skills": ["React", "Rust", "Go"]})
        assert full.score > partial.score

    def test_missing_skills_tracked(self, provider_with_skills):
        result = matching.match_provider(provider_with_skills, {"skills": ["React", "Rust"]})
        assert "Rust" in result.missing

    def test_rank_orders_by_score(self, provider_with_skills, db):
        from apps.talent.models import ProfileVisibility, Provider

        weak = Provider.objects.create(
            provider_type="freelancer",
            slug="p2",
            name="New Dev",
            visibility=ProfileVisibility.MARKETPLACE,
            rating=0,
            review_count=0,
            completed_projects=0,
            availability="booked",
        )
        ranked = matching.rank_providers(
            [weak, provider_with_skills], {"skills": ["React", "Node.js"]}
        )
        assert ranked[0][0].id == provider_with_skills.id
