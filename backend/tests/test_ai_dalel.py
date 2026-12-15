"""Spec 05: Dalel engines end to end (baseline, schema, merge guards, API, queue, hooks)."""

from __future__ import annotations

import ast
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.ai import hooks, routing
from apps.ai.dalel import moderation, runtime
from apps.ai.dalel.base import ENGINES, no_new_numbers
from apps.ai.dalel.brief import CLARIFY, EXTRACT, merge_brief
from apps.ai.dalel.contract import CONTRACT
from apps.ai.dalel.dispute import DISPUTE, payload_from_dispute
from apps.ai.dalel.explain import BLUEPRINT, MATCH, ROUTE
from apps.ai.dalel.proposal import PROPOSAL
from apps.ai.evals.fixtures import eval_freelancer, seed_ontology
from apps.ai.models import AICall, AIJob
from apps.ai.schema import validate
from apps.engine import registry
from apps.engine.models import EngineRun, RunStatus
from tests.ai_helpers import enable
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db

API = "/api/v1"


@pytest.fixture(autouse=True)
def _fresh_cache():
    cache.clear()


def _client(user=None):
    c = APIClient()
    if user is not None:
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def _data(resp):
    return resp.json()["data"]


# ── registration ───────────────────────────────────────────────────────────────
def test_every_engine_is_defined_registered_on_queue_ai_and_has_a_schema():
    assert set(ENGINES) == set(routing.ENGINE_NAMES)
    for name in routing.ENGINE_NAMES:
        spec = registry.get(name)
        assert spec.queue == "ai" and spec.budget == "ai"
        assert ENGINES[name].schema is not None
    daily = registry.get("progress.digest_daily")
    assert daily.queue == "bulk"


def test_staff_and_internal_engines_are_not_user_engines():
    assert ENGINES["dispute.summarise"].audience == "staff"
    assert ENGINES["moderation.screen"].audience == "internal"
    assert ENGINES["progress.digest"].audience == "internal"


# ── merge guards (deterministic first) ─────────────────────────────────────────
def test_no_new_numbers_blocks_invented_figures_and_reads_arabic_digits():
    no_new_numbers("budget 5000 in 3 weeks", "about 5,000 within 3 weeks")
    no_new_numbers("الميزانية ٥٠٠٠", "5000")
    with pytest.raises(ValueError):
        no_new_numbers("budget 5000", "it will cost 4500")


def test_moderation_model_can_escalate_but_never_relax():
    base = moderation.screen_text("call me on whatsapp")
    assert base["decision"] == "review"
    ai_allow = {"decision": "allow", "reasons": [], "suggested_fix": None}
    assert moderation.MODERATION.merge({}, base, ai_allow)["decision"] == "review"
    ai_block = {
        "decision": "block",
        "reasons": [{"policy": "x", "evidence": "y"}],
        "suggested_fix": "Remove it.",
    }
    merged = moderation.MODERATION.merge({}, base, ai_block)
    assert merged["decision"] == "block" and merged["source"] == "ai"
    assert merged["reasons"][-1]["policy"] == "x" and merged["suggested_fix"] == "Remove it."


def test_moderation_is_confident_only_on_a_rule_block():
    d = moderation.MODERATION
    assert d.confident({}, {"decision": "block"}) is True
    assert d.confident({}, {"decision": "review"}) is False
    assert d.confident({}, {"decision": "allow"}) is False


@pytest.mark.parametrize(
    "text,decision",
    [
        ("Modern logo design, 3 concepts, 2 revisions", "allow"),
        ("كلمني على واتساب", "review"),
        ("ادفعلي مباشر فودافون كاش", "review"),
        ("write your thesis for you", "block"),
        ("شراء متابعين انستجرام", "block"),
        ("rank #1 guaranteed on google", "review"),
        ("my number 01012345678", "review"),
        ("iban EG380019000500000000263180002", "review"),
    ],
)
def test_moderation_rules(text, decision):
    assert moderation.screen_text(text)["decision"] == decision


def test_brief_merge_keeps_baseline_and_filters_invented_skills():
    seed_ontology()
    baseline = EXTRACT.baseline({"text": "عايز موقع ووردبريس ميزانيتي 20 ألف جنيه"}, None)
    ai = {
        "goal": "x",
        "intent": "build_new",
        "deliverables": ["Website"],
        "skills": ["Shopify", "Quantum Telepathy"],
        "industry": "Retail",
        "budget": {"min": 1, "max": 2, "currency": "USD", "budget_is_estimate": False},
        "timeline_days": 45,
        "priority": "speed",
        "constraints": [],
        "assumptions": [{"text": "Hosting included", "confidence": 0.3}],
        "unknowns": ["Domain name"],
        "clarifying_questions": [{"id": "q1", "question": "هل لديك دومين؟", "why": "w"}],
        "language": "ar",
        "confidence": 0.8,
    }
    out = merge_brief(baseline, ai)
    assert out["budgetMin"] == 20000 and out["currency"] == "EGP"  # baseline budget wins
    assert "Shopify" in out["skills"] and "Quantum Telepathy" not in out["skills"]
    assert "WordPress" in out["skills"]
    assert out["timeline"] == "45 days" and out["priority"] == "speed"
    assert out["clarifications"] == ["هل لديك دومين؟"] and out["missing"] == []
    assert out["aiAssumptions"] == ["Hosting included"] and out["industry"] == "Retail"


def test_brief_merge_fills_a_missing_budget_from_the_model():
    seed_ontology()
    baseline = EXTRACT.baseline({"text": "I need a Shopify store"}, None)
    ai = {
        "goal": "g",
        "intent": "build_new",
        "deliverables": [],
        "skills": [],
        "industry": None,
        "budget": {"min": 3000, "max": None, "currency": "usd", "budget_is_estimate": True},
        "timeline_days": None,
        "priority": "balanced",
        "constraints": [],
        "assumptions": [],
        "unknowns": [],
        "clarifying_questions": [],
        "language": "en",
        "confidence": 0.5,
    }
    out = merge_brief(baseline, ai)
    assert (out["budgetMin"], out["budgetMax"], out["currency"]) == (3000.0, 3000.0, "USD")
    assert out["budgetKnown"] is True and "budget" not in out["missing"]


def test_clarify_keeps_what_the_brief_already_knew():
    seed_ontology()
    brief = {
        "scope": "Need a Shopify store",
        "goal": "Need a Shopify store",
        "skills": ["Shopify"],
        "budgetMin": 5000,
        "budgetMax": 5000,
        "budgetKnown": True,
        "currency": "USD",
        "currencyKnown": True,
    }
    out = CLARIFY.baseline({"brief": brief, "answers": [{"answer": "in 6 weeks"}]}, None)
    assert out["timeline"] == "6 weeks" and out["budgetMin"] == 5000 and out["currency"] == "USD"
    assert out["missing"] == [] and "timeline" in out["changed_fields"]


def test_route_check_rejects_unknown_routes_and_new_prices():
    payload = {"brief": {"goal": "build a website for my shop", "skills": []}}
    base = ROUTE.baseline(payload, None)
    check = ROUTE.check(payload, base)
    good = {
        "routes": [
            {"route": base["routes"][0]["route"], "why": "Fits your goal.", "tradeoff": "Cost."}
        ],
        "summary": "Start here.",
    }
    check(good)
    with pytest.raises(ValueError):
        check({**good, "routes": [{"route": "teleport", "why": "x", "tradeoff": "y"}]})
    with pytest.raises(ValueError):
        check({**good, "summary": "It costs 9999 dollars."})


def test_blueprint_merge_keeps_budget_and_splits_payout_to_100():
    payload = {"brief": {"goal": "an app", "budgetMax": 9000, "currency": "USD"}, "path": "team"}
    base = BLUEPRINT.baseline(payload, None)
    ai = {
        "deliverables": [{"title": "App", "description": "d"}],
        "milestones": [
            {
                "title": f"M{i}",
                "deliverables": ["x"],
                "acceptance_criteria": ["works"],
                "estimated_days": 14,
            }
            for i in range(3)
        ],
        "roles": [{"role": "Dev", "skills": ["Python"], "effort": "high"}],
        "risks": [{"risk": "Scope creep on the admin area", "mitigation": "Freeze scope"}],
        "scope_vs_budget": "tight",
        "notes": "n",
    }
    out = BLUEPRINT.merge(payload, base, ai)
    assert out["budget"] == base["budget"] and out["id"] == base["id"]
    assert sum(m["payoutPct"] for m in out["milestones"]) == 100 and len(out["milestones"]) == 3
    assert out["scopeVsBudget"] == "tight" and out["roles"][0]["allocation"] == "full-time"
    with pytest.raises(Exception):  # fewer than 2 milestones is invalid output
        validate(BLUEPRINT.schema, {**ai, "milestones": ai["milestones"][:1]})


def test_match_explain_batches_one_unit_per_candidate_and_checks_numbers():
    cands = [
        {
            "id": f"c{i}",
            "name": f"N{i}",
            "why": ["Matches required skills: Python"],
            "risk": {"note": "Confirm scope."},
        }
        for i in range(7)
    ]
    payload = {"brief": {"goal": "python"}, "_candidates": cands}
    base = MATCH.baseline(payload, None)
    assert len(base["items"]) == 5  # shortlist cap
    units = MATCH.units(payload, base)
    assert len(units) == 5
    check = MATCH.check(*units[0])
    check({"why": "Knows Python.", "watch_out": "Confirm scope."})
    with pytest.raises(ValueError):
        check({"why": "Rated 4.9 by 120 clients.", "watch_out": "x"})
    assert MATCH.assemble(base, ["a", "b"]) == {"items": ["a", "b"]}


def test_proposal_check_enforces_the_freelancers_price_band():
    user = eval_freelancer()  # 20 USD/h; a "developer" brief has 4 milestones -> 800..1600
    payload = {"project": "Need a Django developer for an API, 2 weeks"}
    base = PROPOSAL.baseline(payload, user)
    assert (base["plan"]["price"]["min"], base["plan"]["price"]["max"]) == (800, 1600)
    check = PROPOSAL.check(payload, base)
    ai = {
        "cover": "I can build the API.",
        "approach": ["Plan", "Build"],
        "milestones": [],
        "total_price": 1000,
        "currency": "USD",
        "price_note": None,
        "questions": [],
        "relevant_work_ids": [],
    }
    check(ai)
    with pytest.raises(ValueError):
        check({**ai, "total_price": 5000})
    with pytest.raises(ValueError):
        check({**ai, "cover": "I have 12 years of experience."})
    merged = PROPOSAL.merge(payload, base, ai)
    assert merged["plan"] == base["plan"] and merged["fit"] == base["fit"]
    assert merged["proposal"].startswith("I can build the API.")


def test_proposal_without_a_band_rejects_any_price():
    base = PROPOSAL.baseline({"project": "Need a React developer for a dashboard"}, None)
    check = PROPOSAL.check({"project": "Need a React developer for a dashboard"}, base)
    ai = {
        "cover": "Hello.",
        "approach": [],
        "milestones": [],
        "total_price": 100,
        "currency": "USD",
        "price_note": None,
        "questions": [],
        "relevant_work_ids": [],
    }
    with pytest.raises(ValueError):
        check(ai)


def test_contract_only_picks_library_codes_and_known_variables():
    payload = {
        "proposal": {
            "scope": "Site",
            "milestones": [{"title": "A", "price": 10}],
            "total_price": 10,
            "currency": "USD",
            "start_date": "2026-12-20",
        }
    }
    base = CONTRACT.baseline(payload, None)
    assert base["library_approved"] is False
    check = CONTRACT.check(payload, base)
    full = {
        "clauses": [{"code": c["code"], "variables": c["variables"]} for c in base["clauses"]],
        "from_recap": [],
        "needs_human_review": [],
    }
    check(full)
    with pytest.raises(ValueError, match="not in the approved library"):
        check({**full, "clauses": full["clauses"] + [{"code": "INVENTED", "variables": {}}]})
    with pytest.raises(ValueError, match="variables"):
        bad = [dict(full["clauses"][0], variables={"secret": "x"})] + full["clauses"][1:]
        check({**full, "clauses": bad})
    with pytest.raises(ValueError, match="required clause"):
        check({**full, "clauses": full["clauses"][:2]})
    assert CONTRACT.confident(payload, base) is True  # no recap: nothing for a model to add
    assert CONTRACT.confident({**payload, "recap": "client wants NDA"}, base) is False


def test_dispute_check_rejects_unknown_evidence_ids_and_builds_payload_from_a_dispute():
    from apps.engagement.models import Dispute

    owner = UserFactory()
    d = Dispute.objects.create(
        opened_by=owner,
        reason="Late delivery",
        evidence=[{"id": "A", "side": "client", "text": "chat"}, "plain note"],
    )
    payload = payload_from_dispute(d)
    assert [e["id"] for e in payload["evidence"]] == ["A", "E2"]
    assert payload["evidence"][1]["side"] == "unknown"
    base = DISPUTE.baseline(payload, None)
    check = DISPUTE.check(payload, base)
    ok = dict(base)
    check(ok)
    bad = dict(base, timeline=[{"date": "d", "event": "e", "evidence_ids": ["ZZZ"]}])
    with pytest.raises(ValueError):
        check(bad)


# ── API: AI off (the default) ──────────────────────────────────────────────────
def test_analyze_default_response_is_unchanged_plus_ai_off():
    seed_ontology()
    resp = _client().post(
        f"{API}/engagement/analyze",
        {"text": "Need a Shopify store, 5000 USD, 4 weeks"},
        format="json",
    )
    assert resp.status_code == 200
    body = _data(resp)
    assert body["ai"] == {"status": "off", "runId": None}
    assert body["brief"]["skills"] == ["Shopify"] and "_intent" not in body["brief"]
    assert not AIJob.objects.exists() and not AICall.objects.exists()
    assert not EngineRun.objects.filter(engine="brief.extract").exists()


def test_reply_without_a_brief_is_unchanged():
    body = _data(_client().post(f"{API}/engagement/reply", {"text": "hi"}, format="json"))
    assert set(body) == {"id", "role", "content", "at", "suggestions"}


def test_reply_with_a_brief_returns_the_reread_brief():
    seed_ontology()
    brief = {"scope": "Need a logo", "goal": "Need a logo", "skills": ["Logo Design"]}
    body = _data(
        _client().post(
            f"{API}/engagement/reply", {"text": "budget 300 USD", "brief": brief}, format="json"
        )
    )
    assert body["brief"]["budgetMin"] == 300 and body["ai"]["status"] == "off"


def test_run_endpoint_returns_baseline_and_validates_input():
    user = UserFactory()
    c = _client(user)
    ok = c.post(
        f"{API}/ai/runs",
        {"engine": "route.explain", "payload": {"brief": {"goal": "build an app"}}},
        format="json",
    )
    body = _data(ok)
    assert ok.status_code == 200 and body["ai"]["status"] == "off" and body["baseline"]["routes"]
    for bad in (
        {"engine": "dispute.summarise", "payload": {}},  # staff engine
        {"engine": "nope", "payload": {}},
        {"engine": "route.explain", "payload": "x"},
        {"engine": "route.explain", "payload": {"_candidates": []}},
        {"engine": "brief.extract", "payload": {"text": "x" * 25000}},
    ):
        assert c.post(f"{API}/ai/runs", bad, format="json").status_code == 400
    assert (
        c.post(
            f"{API}/ai/runs", {"engine": "brief.extract", "payload": {}}, format="json"
        ).status_code
        == 400
    )  # missing text: payload does not fit
    assert _client().post(f"{API}/ai/runs", {}, format="json").status_code == 401


def test_proposal_draft_default_keeps_the_deterministic_letter():
    user = eval_freelancer()
    resp = _client(user).post(
        f"{API}/ai/proposal-draft",
        {"project": "Need a Django developer for an API in 2 weeks"},
        format="json",
    )
    body = _data(resp)
    assert resp.status_code == 200 and body["ai"]["status"] == "off"
    assert body["proposal"].startswith("Hello,") and body["requiresHumanSend"] is True


# ── API: AI on (fake adapter, eager Celery) ────────────────────────────────────
EXTRACT_ANSWER = {
    "goal": "Shopify store",
    "intent": "build_new",
    "deliverables": ["Store"],
    "skills": ["Shopify", "Figma"],
    "industry": None,
    "budget": {"min": None, "max": None, "currency": None, "budget_is_estimate": False},
    "timeline_days": None,
    "priority": "balanced",
    "constraints": [],
    "assumptions": [],
    "unknowns": ["Domain"],
    "clarifying_questions": [{"id": "q1", "question": "Do you have a domain?", "why": "Setup"}],
    "language": "en",
    "confidence": 0.7,
}


def test_analyze_live_queues_a_run_and_the_poll_returns_the_refined_brief(
    django_capture_on_commit_callbacks,
):
    seed_ontology()
    user = UserFactory()
    fake = enable("brief.extract", [EXTRACT_ANSWER])
    c = _client(user)
    with django_capture_on_commit_callbacks(execute=True):
        resp = c.post(
            f"{API}/engagement/analyze",
            {"text": "I need a Shopify store, email me at sara@example.com"},
            format="json",
        )
    body = _data(resp)
    assert resp.status_code == 200 and body["ai"]["status"] == "queued"
    run_id = body["ai"]["runId"]
    assert body["brief"]["clarifications"][0] != "Do you have a domain?"  # baseline shown first

    poll = _data(c.get(f"{API}/ai/runs/{run_id}"))
    assert poll["status"] == "done" and poll["aiStatus"] == "ok" and poll["disclosure"] is True
    assert "Figma" in poll["refined"]["skills"] and "Shopify" in poll["refined"]["skills"]
    assert poll["refined"]["clarifications"] == ["Do you have a domain?"]
    assert poll["baseline"]["clarifications"] == body["brief"]["clarifications"]  # for Revert
    assert "sara@example.com" not in fake.requests[0].user  # redacted before the model
    assert "[EMAIL]" in fake.requests[0].user

    run = EngineRun.objects.get(engine="brief.extract")
    assert run.status == RunStatus.SUCCEEDED and run.tokens_in == 100 and run.cost_usd > 0
    assert AICall.objects.get().cost_usd == run.cost_usd
    assert AIJob.objects.get().payload == {}  # the user's text is not kept
    assert _client(UserFactory()).get(f"{API}/ai/runs/{run_id}").status_code == 404
    assert _client().get(f"{API}/ai/runs/{run_id}").status_code == 401


def test_a_failed_model_call_leaves_the_baseline_and_the_poll_says_so(
    django_capture_on_commit_callbacks,
):
    from apps.ai.adapters import AdapterError

    seed_ontology()
    user = UserFactory()
    enable("brief.extract", [AdapterError("503")])
    c = _client(user)
    with django_capture_on_commit_callbacks(execute=True):
        body = _data(c.post(f"{API}/engagement/analyze", {"text": "Need a logo"}, format="json"))
    poll = _data(c.get(f"{API}/ai/runs/{body['ai']['runId']}"))
    assert poll["status"] == "done" and poll["aiStatus"] == "error"
    assert poll["refined"] is None and poll["disclosure"] is False


def test_anonymous_analyze_never_queues_a_model_call():
    enable("brief.extract", [EXTRACT_ANSWER])
    body = _data(
        _client().post(f"{API}/engagement/analyze", {"text": "Need a logo"}, format="json")
    )
    assert body["ai"] == {"status": "anonymous", "runId": None} and not AIJob.objects.exists()


def test_if_queueing_breaks_the_non_ai_answer_is_still_returned(monkeypatch):
    seed_ontology()
    enable("brief.extract", [EXTRACT_ANSWER])
    monkeypatch.setattr(runtime.runner, "enqueue", lambda *a, **k: 1 / 0)
    resp = _client(UserFactory()).post(
        f"{API}/engagement/analyze", {"text": "Need a Shopify store"}, format="json"
    )
    body = _data(resp)
    assert resp.status_code == 200 and body["ai"]["status"] == "unavailable"
    assert body["brief"]["skills"] == ["Shopify"]


def test_stale_queued_job_is_reported_failed():
    user = UserFactory()
    job = AIJob.objects.create(engine="brief.extract", actor=user, status="queued")
    AIJob.objects.filter(pk=job.pk).update(created_at=timezone.now() - timedelta(minutes=10))
    body = _data(_client(user).get(f"{API}/ai/runs/{job.uuid}"))
    assert body["status"] == "failed"


def test_budget_exceeded_run_returns_baseline(django_capture_on_commit_callbacks, settings):
    seed_ontology()
    settings.AI_BUDGETS_USD = {"user_daily": 0.0000001}
    user = UserFactory()
    fake = enable("brief.extract", [EXTRACT_ANSWER])
    c = _client(user)
    with django_capture_on_commit_callbacks(execute=True):
        body = _data(c.post(f"{API}/engagement/analyze", {"text": "Need a logo"}, format="json"))
    poll = _data(c.get(f"{API}/ai/runs/{body['ai']['runId']}"))
    assert poll["aiStatus"] == "budget_exceeded" and poll["refined"] is None
    assert fake.requests == []


def test_proposal_draft_live_replaces_only_the_letter(django_capture_on_commit_callbacks):
    user = eval_freelancer()
    answer = {
        "cover": "I can deliver this API with Django.",
        "approach": ["Plan", "Build"],
        "milestones": [],
        "total_price": 0,
        "currency": "USD",
        "price_note": None,
        "questions": ["Which database do you use?"],
        "relevant_work_ids": [],
    }
    enable("proposal.draft", [answer])
    c = _client(user)
    with django_capture_on_commit_callbacks(execute=True):
        body = _data(
            c.post(
                f"{API}/ai/proposal-draft",
                {"project": "Need a Django developer for an API in 2 weeks"},
                format="json",
            )
        )
    poll = _data(c.get(f"{API}/ai/runs/{body['ai']['runId']}"))
    assert poll["refined"]["proposal"].startswith("I can deliver this API with Django.")
    assert poll["refined"]["plan"] == body["plan"] and poll["refined"]["fit"] == body["fit"]
    assert body["proposal"].startswith("Hello,")  # the immediate answer stayed deterministic


# ── staff endpoints ────────────────────────────────────────────────────────────
def _staff():
    return UserFactory(role="platform_admin", is_staff=True)


def test_staff_overview_needs_permission_and_reports_real_numbers():
    assert _client().get(f"{API}/staff/ai/overview").status_code == 401
    assert _client(UserFactory()).get(f"{API}/staff/ai/overview").status_code == 403
    AICall.objects.create(
        engine="route.explain",
        model="m",
        outcome="ok",
        cost_usd=Decimal("0.5"),
        tokens_in=10,
        tokens_out=5,
    )
    AICall.objects.create(engine="route.explain", model="m", outcome="cache", cache_hit=True)
    AICall.objects.create(engine="brief.extract", model="m", outcome="error")
    resp = _client(_staff()).get(f"{API}/staff/ai/overview")
    body = _data(resp)
    assert resp.status_code == 200
    assert body["totals"]["calls"] == 3 and Decimal(body["totals"]["cost_usd"]) == Decimal("0.5")
    assert body["totals"]["cache_hit_rate"] == round(1 / 3, 4)
    assert body["totals"]["failure_rate"] == round(1 / 3, 4)
    by_engine = {r["engine"]: r for r in body["by_engine"]}
    assert by_engine["route.explain"]["calls"] == 2 and len(body["by_day"]) == 1
    # 12: Spec 09 added vetting.score and Spec 05 task 6.8 meeting.recap (seeded disabled).
    assert len(body["engines"]) == 12 and not any(e["enabled"] for e in body["engines"])
    assert {e["engine"] for e in body["evals"]} == set(routing.ENGINE_NAMES)


def test_dispute_summary_is_staff_only():
    from apps.engagement.models import Dispute

    d = Dispute.objects.create(
        opened_by=UserFactory(),
        reason="Late",
        evidence=[{"id": "E1", "side": "client", "text": "chat log", "date": "2026-11-01"}],
    )
    url = f"{API}/staff/ai/dispute-summary"
    assert (
        _client(UserFactory()).post(url, {"disputeId": str(d.uuid)}, format="json").status_code
        == 403
    )
    resp = _client(_staff()).post(url, {"disputeId": str(d.uuid)}, format="json")
    body = _data(resp)
    assert resp.status_code == 200 and body["baseline"]["timeline"][0]["evidence_ids"] == ["E1"]
    assert body["ai"]["status"] == "off"
    assert _client(_staff()).post(url, {"disputeId": "nope"}, format="json").status_code == 404


# ── moderation hook ────────────────────────────────────────────────────────────
def _service_in_review():
    from apps.marketplace.models import Service, ServiceStatus
    from apps.talent.models import ProfileVisibility, Provider

    user = UserFactory(role="freelancer")
    provider = Provider.objects.create(
        owner_user=user,
        provider_type="freelancer",
        slug="m1",
        name="M1",
        visibility=ProfileVisibility.MARKETPLACE,
    )
    svc = Service.objects.create(
        provider=provider,
        slug="s1",
        title="Logo design",
        description="Call me on 01012345678",
        status=ServiceStatus.REVIEW,
    )
    return user, svc


def test_submitting_a_service_stores_the_rule_screen_and_staff_see_it():
    user, _ = _service_in_review()
    c = _client(user)
    sid = c.post(f"{API}/freelancer/services/save", {"title": "Fast web design"}, format="json")
    sid = _data(sid)["id"]
    c.post(
        f"{API}/freelancer/services/save",
        {"id": sid, "description": "Whatsapp me", "status": "published"},
        format="json",
    )
    queue = _data(_client(_staff()).get(f"{API}/staff/moderation/services"))["results"]
    card = next(r for r in queue if r["id"] == sid)
    assert card["status"] == "review"  # the screen never changes the status
    assert card["aiScreen"]["decision"] == "review" and card["aiScreen"]["source"] == "rules"
    assert card["aiScreen"]["reasons"][0]["policy"] == "contact_details"


def test_screen_hook_never_raises(monkeypatch):
    _, svc = _service_in_review()
    monkeypatch.setattr(hooks, "_service_text", lambda s: 1 / 0)
    hooks.screen_service(svc)  # must not raise
    assert hooks.latest_screen(svc.uuid) is None


def test_hook_queues_the_model_check_only_when_live(django_capture_on_commit_callbacks):
    _, svc = _service_in_review()
    answer = {
        "decision": "block",
        "reasons": [{"policy": "scam", "evidence": "pattern"}],
        "suggested_fix": None,
    }
    enable("moderation.screen", [answer])
    with django_capture_on_commit_callbacks(execute=True):
        hooks.screen_service(svc)
    screen = hooks.latest_screen(svc.uuid)
    assert screen["decision"] == "block" and screen["source"] == "ai"
    assert any(r["policy"] == "contact_details" for r in screen["reasons"])  # rule reason kept
    svc.refresh_from_db()
    assert svc.status == "review"


# ── daily digest ───────────────────────────────────────────────────────────────
def _project_with_activity():
    from apps.engagement.models import Milestone, Project

    client_user = UserFactory()
    project = Project.objects.create(client_user=client_user, reference="P-1", name="Shop")
    Milestone.objects.create(project=project, name="Design", state="submitted")
    return client_user, project


def test_daily_digest_does_nothing_while_the_engine_is_off():
    from apps.ai.dalel.batch import run_daily_digests

    _project_with_activity()
    assert run_daily_digests() == {"skipped": "off", "queued": 0}
    assert not AIJob.objects.exists()


def test_daily_digest_queues_one_job_per_project_per_day(django_capture_on_commit_callbacks):
    from apps.ai.dalel.batch import run_daily_digests

    client_user, project = _project_with_activity()
    answer = {
        "headline": "Design is ready for your review.",
        "done": [],
        "in_progress": [],
        "needs_your_action": ["Review Design"],
        "risks": [],
    }
    enable("progress.digest", [answer, answer])
    with django_capture_on_commit_callbacks(execute=True):
        assert run_daily_digests() == {"queued": 1}
    job = AIJob.objects.get(engine="progress.digest")
    assert job.actor == client_user and job.status == "done" and job.ai_status == "ok"
    assert job.result["headline"] == "Design is ready for your review."
    assert job.subject_ref.startswith(str(project.uuid))
    assert run_daily_digests() == {"queued": 0}  # already done today


# ── Spec 05 req 1.4: no model call in a web request ────────────────────────────
APPS = Path(__file__).resolve().parents[1] / "apps"
# The only modules that may import a model SDK / HTTP client for AI or the provider adapters.
ALLOWED = {
    "ai/adapters",
    "ai/providers.py",
    "ai/gateway.py",
    "ai/refine.py",
    "ai/tracing.py",
}
FORBIDDEN = {"anthropic", "openai", "langfuse"}


def _imports(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            yield ("." * node.level) + (node.module or "")
            yield from (f"{'.' * node.level}{node.module or ''}.{a.name}" for a in node.names)


def test_no_module_outside_the_gateway_imports_a_model_sdk_or_adapter():
    offenders = []
    for path in APPS.rglob("*.py"):
        rel = path.relative_to(APPS).as_posix()
        if any(rel == a or rel.startswith(a + "/") for a in ALLOWED) or "/migrations/" in rel:
            continue
        for name in _imports(path):
            root = name.lstrip(".").split(".")[0]
            if (
                root in FORBIDDEN
                or "adapters" in name.split(".")
                or name.endswith("providers.refine")
            ):
                offenders.append((rel, name))
    assert offenders == []


def test_no_view_or_request_path_module_imports_httpx():
    views = [p for p in APPS.rglob("views.py")] + [
        APPS / "ai" / "engines.py",
        APPS / "ai" / "proposal.py",
    ]
    bad = [(p.name, n) for p in views for n in _imports(p) if n.split(".")[0] == "httpx"]
    assert bad == []


def test_assistant_reply_no_longer_calls_a_model(monkeypatch, settings):
    from apps.ai import providers

    settings.AI_PROVIDER, settings.AI_API_KEY = "llm", "sk-test"

    def boom(*a, **k):
        raise AssertionError("a model was called inside the request")

    monkeypatch.setattr(providers.LLMProvider, "_call_llm", boom)
    user = UserFactory()
    body = _data(
        _client(user).post(
            f"{API}/ai/reply", {"prompt": "how do I write a strong proposal"}, format="json"
        )
    )
    assert body["role"] == "assistant" and "proposal" in body["content"].lower()
    seed_ontology()
    pd = _client(eval_freelancer()).post(
        f"{API}/ai/proposal-draft", {"project": "Need a Django developer for an API"}, format="json"
    )
    assert pd.status_code == 200
