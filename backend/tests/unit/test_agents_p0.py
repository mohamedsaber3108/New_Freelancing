"""Regression tests for the Arabic Daleel brief (audit FRL-001) and the proposal assistant."""

import pytest
from django.urls import reverse

from apps.discovery import extraction, router
from apps.discovery.models import Intent


class TestArabicExtraction:
    def test_arabic_service_intent(self):
        text = "محتاج لوجو وهوية بصرية لكافيه صغير"
        assert extraction.classify_intent(text) == Intent.FIND_SERVICE

    def test_arabic_build_intent(self):
        assert extraction.classify_intent("عايز أعمل متجر إلكتروني") == Intent.BUILD

    def test_arabic_fix_intent(self):
        assert extraction.classify_intent("الموقع مش شغال ومحتاج إصلاح") == Intent.FIX

    def test_arabic_digits_and_thousands(self):
        lo, hi = extraction.extract_budget("الميزانية من ٥ ألف إلى ٨٠٠٠ جنيه")
        assert lo == 5000.0 and hi == 8000.0

    def test_k_suffix(self):
        lo, hi = extraction.extract_budget("budget 3k to 6k")
        assert lo == 3000.0 and hi == 6000.0

    def test_arabic_timeline(self):
        assert extraction.extract_timeline("خلال ٣ أسابيع") == "3 weeks"

    def test_currency_egp(self):
        assert extraction.detect_currency("حوالي 5000 جنيه") == "EGP"

    def test_arabic_skill_alias_resolves_only_known_skills(self, db):
        from apps.skills.models import Skill

        Skill.objects.create(key="logo-design", name="Logo Design")
        skills = extraction.extract_skills("محتاج لوجو وهوية بصرية")
        assert "Logo Design" in skills
        assert "Branding" not in skills  # not in the ontology → never invented

    def test_unknown_budget_is_flagged(self, db):
        brief = extraction.build_brief("محتاج لوجو لكافيه صغير")
        assert brief["budgetKnown"] is False
        assert "budget" in brief["missing"]


class TestRouterFitHonesty:
    def test_empty_brief_fit_is_lower_than_informed_brief(self):
        empty = router.route({"_intent": Intent.FIND_SERVICE})
        informed = router.route(
            {"_intent": Intent.FIND_SERVICE, "skills": ["Logo Design"], "budgetMax": 5000}
        )
        assert empty[0]["fit"] < informed[0]["fit"]
        assert any("Low-confidence" in w for w in empty[0]["why"])


@pytest.fixture
def my_provider(db, user):
    from apps.skills.models import Skill
    from apps.talent.models import ProfileVisibility, Provider, ProviderSkill

    react = Skill.objects.create(key="react", name="React")
    Skill.objects.create(key="node", name="Node.js")
    p = Provider.objects.create(
        owner_user=user,
        provider_type="freelancer",
        slug="me",
        name="Sara Dev",
        visibility=ProfileVisibility.MARKETPLACE,
        completed_projects=12,
        hourly_rate_amount=20,
        currency="USD",
    )
    ProviderSkill.objects.create(provider=p, skill=react)
    return p


def _payload(resp):
    body = resp.json()
    return body.get("data", body) if isinstance(body, dict) else body


class TestProposalDraft:
    def test_requires_auth(self, api_client):
        resp = api_client.post(reverse("ai-proposal-draft"), {"project": "x" * 20}, format="json")
        assert resp.status_code in (401, 403)

    def test_rejects_empty_project(self, auth_client):
        resp = auth_client.post(reverse("ai-proposal-draft"), {"project": "hi"}, format="json")
        assert resp.status_code == 400

    def test_draft_uses_my_skills_and_gaps(self, auth_client, my_provider):
        resp = auth_client.post(
            reverse("ai-proposal-draft"),
            {
                "project": "Build a dashboard app with React and Node.js in 4 weeks, budget $2000",
                "clientName": "Omar",
            },
            format="json",
        )
        assert resp.status_code == 200
        data = _payload(resp)
        assert data["fit"]["matchedSkills"] == ["React"]
        assert data["fit"]["skillGaps"] == ["Node.js"]
        assert data["fit"]["readiness"] == "partial_fit"
        assert data["requiresHumanSend"] is True
        assert "Omar" in data["proposal"]
        assert data["plan"]["price"]["min"] is not None
        assert any("Node.js" in q for q in data["questionsForClient"])

    def test_no_profile_is_reported(self, auth_client):
        resp = auth_client.post(
            reverse("ai-proposal-draft"), {"project": "Need a logo for my cafe"}, format="json"
        )
        assert resp.status_code == 200
        assert _payload(resp)["fit"]["readiness"] == "no_profile"
