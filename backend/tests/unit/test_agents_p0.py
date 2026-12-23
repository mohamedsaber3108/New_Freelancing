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

    @pytest.mark.parametrize("text", ["جمهور واسع", "مجموعة كبيرة"])
    def test_gm_inside_a_word_is_not_egp(self, text):
        assert extraction.detect_currency(text) == ""

    @pytest.mark.parametrize(
        "text,code",
        [
            ("it is necessary to start", ""),
            ("necessary work, budget $500", "USD"),
            ("budget 500 SAR", "SAR"),
            ("$500 or 2000 ريال", "USD"),
            ("2000 ريال or $500", "SAR"),
            ("aedx and usdt tokens", ""),
        ],
    )
    def test_currency_word_boundaries_and_priority(self, text, code):
        assert extraction.detect_currency(text) == code

    @pytest.mark.parametrize(
        "text",
        ["نبدأ في 2026 وكلمني على 01012345678", "we have 500 users and 3000 visits"],
    )
    def test_number_without_currency_is_not_money(self, text):
        assert extraction.extract_budget(text) == (None, None)

    def test_single_figure_is_not_a_band(self):
        assert extraction.extract_budget("around $10000") == (10000.0, 10000.0)

    def test_budget_without_currency_word_has_unknown_currency(self, db):
        brief = extraction.build_brief("محتاج لوجو بميزانية 5 ألف")
        assert brief["budgetKnown"] is True and brief["budgetMax"] == 5000.0
        assert brief["currencyKnown"] is False and brief["currency"] == ""

    def test_unknown_budget_is_flagged(self, db):
        brief = extraction.build_brief("محتاج لوجو لكافيه صغير")
        assert brief["budgetKnown"] is False
        assert "budget" in brief["missing"]


# (text, intent, budgetMin, budgetMax, currency, timeline). A single figure stays one figure; no currency word means currency "".
ARABIC_BRIEFS = [
    (
        "محتاج لوجو لكافيه خلال ٣ أسابيع بميزانية ٥٠٠٠ جنيه",
        Intent.FIND_SERVICE,
        5000,
        5000,
        "EGP",
        "3 weeks",
    ),
    (
        "عايز أعمل متجر إلكتروني من ٥ ألف إلى ٨ ألف جنيه خلال ٢ شهر",
        Intent.BUILD,
        5000,
        8000,
        "EGP",
        "2 months",
    ),
    ("الموقع مش شغال ومحتاج إصلاح بسرعة", Intent.FIX, 0, 0, "", ""),
    (
        "محتاج استشارة في التسويق الرقمي، الميزانية 300 دولار",
        Intent.GET_CONSULTATION,
        300,
        300,
        "USD",
        "",
    ),
    (
        "مطلوب مصمم جرافيك لتصميم بوستر خلال ١٠ أيام بميزانية ١٥٠٠ ج.م",
        Intent.FIND_SERVICE,
        1500,
        1500,
        "EGP",
        "10 days",
    ),
    ("عايز فريق تطوير لتطبيق موبايل خلال ٣ شهور", Intent.FIND_TEAM, 0, 0, "", "3 months"),
    (
        "محتاج مطور بايثون بميزانية من 2,000 إلى 4,000 ريال",
        Intent.FIND_TALENT,
        2000,
        4000,
        "SAR",
        "",
    ),
    ("تدقيق ومراجعة لموقع الشركة، عاجل", Intent.DIAGNOSE, 0, 0, "", "ASAP"),
    ("عايز مجموعة مصممين لجمهور واسع", Intent.FIND_TALENT, 0, 0, "", ""),
    ("محتاج دعم شهري لمتجر بميزانية ٣ ألف دولار", Intent.RETAINER, 3000, 3000, "USD", ""),
]


@pytest.mark.parametrize("text,intent,bmin,bmax,currency,timeline", ARABIC_BRIEFS)
def test_arabic_brief_end_to_end(db, text, intent, bmin, bmax, currency, timeline):
    brief = extraction.build_brief(text)
    assert brief["_intent"] == intent
    assert brief["budgetMin"] == pytest.approx(bmin)
    assert brief["budgetMax"] == pytest.approx(bmax)
    assert brief["currency"] == currency
    assert brief["timeline"] == timeline
    assert brief["budgetKnown"] is bool(bmax)
    assert brief["currencyKnown"] is bool(currency)


@pytest.mark.django_db  # the router reads real catalog prices (Spec 11)
class TestRouterConfidence:
    def test_empty_brief_fit_is_lower_than_informed_brief(self):
        empty = router.route({"_intent": Intent.FIND_SERVICE})
        informed = router.route(
            {"_intent": Intent.FIND_SERVICE, "skills": ["Logo Design"], "budgetMax": 5000}
        )
        assert empty[0]["fit"] < informed[0]["fit"]
        assert empty[0]["fit"] <= 72
        assert any("Low-confidence" in w for w in empty[0]["why"])
        assert empty[0]["estimatedConfidence"] == "low"
        assert informed[0]["estimatedConfidence"] == "high"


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


@pytest.fixture(autouse=True)
def _fresh_throttle_cache():
    """Throttle counters live in the cache; keep every test on its own budget."""
    from django.core.cache import cache

    cache.clear()
    yield
    cache.clear()


class TestProposalDraft:
    def test_throttle_returns_429_after_limit(self, auth_client, monkeypatch):
        from rest_framework.throttling import ScopedRateThrottle

        monkeypatch.setattr(
            ScopedRateThrottle, "THROTTLE_RATES", {"ai_proposal": "3/min"}, raising=False
        )
        url = reverse("ai-proposal-draft")
        codes = [
            auth_client.post(url, {"project": "Need a logo for my cafe"}, format="json").status_code
            for _ in range(4)
        ]
        assert codes == [200, 200, 200, 429]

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

    @pytest.mark.parametrize(
        "body",
        [
            {"project": 12345},
            {"project": ["a", "b"]},
            {"project": {"x": 1}},
            {"project": "Need a logo for my cafe", "clientName": 5},
            {"project": "Need a logo for my cafe", "clientName": ["x"]},
            ["not", "an", "object"],
        ],
    )
    def test_wrong_types_return_400(self, auth_client, body):
        resp = auth_client.post(reverse("ai-proposal-draft"), body, format="json")
        assert resp.status_code == 400

    def test_no_profile_is_reported(self, auth_client):
        resp = auth_client.post(
            reverse("ai-proposal-draft"), {"project": "Need a logo for my cafe"}, format="json"
        )
        assert resp.status_code == 200
        assert _payload(resp)["fit"]["readiness"] == "no_profile"


class TestPriceCurrencyGuard:
    def _post(self, auth_client, text):
        resp = auth_client.post(reverse("ai-proposal-draft"), {"project": text}, format="json")
        assert resp.status_code == 200
        return _payload(resp)

    def test_same_currency_compares(self, auth_client, my_provider):
        data = self._post(auth_client, "Build a React dashboard in 4 weeks, budget $1000")
        assert "within the client's budget" in data["plan"]["price"]["basis"]

    @pytest.mark.parametrize(
        "text",
        [
            "Build a React dashboard in 4 weeks, budget 5000 egp",  # provider is USD
            "Build a React dashboard in 4 weeks, budget 5k",  # currency not stated
        ],
    )
    def test_different_or_unstated_currency_is_not_compared(self, auth_client, my_provider, text):
        data = self._post(auth_client, text)
        basis = data["plan"]["price"]["basis"]
        assert "within" not in basis and "outside" not in basis
        assert "different or unstated currency" in basis

    def test_provider_egp_vs_usd_brief(self, auth_client, my_provider):
        my_provider.currency = "EGP"
        my_provider.save()
        data = self._post(auth_client, "Build a React dashboard in 4 weeks, budget $2000")
        basis = data["plan"]["price"]["basis"]
        assert "within" not in basis and "outside" not in basis

    def test_client_budget_fallback_uses_client_currency(self, auth_client, my_provider):
        my_provider.currency = "EGP"
        my_provider.hourly_rate_amount = None
        my_provider.starting_price_amount = None
        my_provider.save()
        data = self._post(auth_client, "Build a React dashboard in 4 weeks, budget $2000")
        price = data["plan"]["price"]
        assert price["basis"] == "the client's stated budget"
        assert price["currency"] == "USD"

    def test_client_budget_fallback_without_currency_is_empty(self, auth_client, my_provider):
        my_provider.currency = "EGP"
        my_provider.hourly_rate_amount = None
        my_provider.starting_price_amount = None
        my_provider.save()
        data = self._post(auth_client, "Build a React dashboard in 4 weeks, budget 5k")
        price = data["plan"]["price"]
        assert price["basis"] == "the client's stated budget"
        assert price["currency"] == ""

    def test_assumptions_are_returned_as_data_and_letter_has_no_price(
        self, auth_client, my_provider
    ):
        data = self._post(auth_client, "Build a React dashboard in 4 weeks, budget $1000")
        assert data["plan"]["assumedHoursPerMilestone"] == {"min": 10, "max": 20}
        assert data["plan"]["assumedStartingPriceFactor"] == 1.5
        assert data["requirements"]["currencyKnown"] is True
        price = data["plan"]["price"]
        assert price["min"] is not None
        for figure in (price["min"], price["max"]):
            assert f"{figure:.0f}" not in data["proposal"]
        assert "price" not in data["proposal"].lower().replace("final price", "")

    def test_starting_price_basis_names_the_assumed_factor(self, auth_client, my_provider):
        my_provider.starting_price_amount = 100
        my_provider.save()
        data = self._post(auth_client, "Build a React dashboard in 4 weeks")
        assert "assumed ×1.5" in data["plan"]["price"]["basis"]
