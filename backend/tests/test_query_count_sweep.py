"""Spec 13 task 9: a query-count test for every list endpoint.

The sweep walks the URL resolver, calls every GET route without path parameters as three kinds
of user (staff, client, freelancer) and keeps the ones whose answer is a list (`results`, `items`
or a bare list). That is the list of list endpoints. Then:

1. `test_the_sweep_finds_exactly_the_known_list_endpoints` compares the walk with the pinned
   LIST_ENDPOINTS (90). A new list endpoint fails it until someone adds it on purpose, and a
   broken walk cannot pass for "no list endpoints".
2. `test_every_list_endpoint_has_a_query_budget` measures every one of them and fails when one
   uses more than QUERY_BUDGET queries.
3. `test_growth_*` seeds 1 row, then 5 more, and checks that the same user sees more rows and
   that the query count stays the same. GROWTH has a seed for every list endpoint except the
   ones in NOT_GROWTH_TESTED, each with its reason. A test fails when an endpoint is in neither.
   KNOWN_N_PLUS_ONE lists the endpoints this found with one extra query per row. They are strict
   xfails, so fixing one turns its test red until the line is removed.
4. List routes with path parameters (/projects/<id>/risks) are walked with real seeded ids
   (PATH_PARAMS) and pinned in PATH_GROWTH. Routes whose object is not seeded are pinned in
   PATH_UNSEEDED.

shortcut: the growth seeds use one user and plain model rows, so a query that depends on who asks
(permissions, shared rows) is not exercised. Add a second user when that matters.
"""

import re
from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import URLResolver, get_resolver
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import VerificationCase
from apps.ai.models import AIConversation, AIMessage
from apps.billing.models import PayoutBatch, PayoutBatchItem, Retainer
from apps.buying.models import ConsultationSlot, SolutionEstimateRequest, TeamRequest
from apps.core import audit
from apps.core.models import MakerChecker
from apps.discovery.models import MatchInvite, MatchRequest
from apps.engagement.models import (
    ChangeRequest,
    ClientRequest,
    Dispute,
    HandoverPack,
    Integration,
    InterviewSchedule,
    Milestone,
    MilestoneSubmission,
    Project,
    ProjectMeetingRecap,
    ProjectRisk,
    Task,
    TaskColumn,
    Timesheet,
)
from apps.finance.models import (
    Chargeback,
    Credit,
    Invoice,
    LedgerAccount,
    LedgerEntry,
    LedgerTransaction,
    Order,
    PaymentIntent,
    PaymentLink,
    Payout,
    PayoutDestination,
    ReconciliationMismatch,
    ReconciliationRun,
    Refund,
    RefundCase,
)
from apps.growth.models import Referral, ReferralCode
from apps.legal.models import (
    AccountDeletionRequest,
    BreachIncident,
    ConsentRecord,
    DataExportRequest,
    PolicyAcceptance,
    PolicyDocument,
    PolicyVersion,
    PrivacyRequest,
    Processor,
)
from apps.marketplace.models import Service, ServiceAddon, ServicePackage, Solution
from apps.organizations.models import (
    ApprovalPolicy,
    ApprovalRequest,
    Budget,
    PrivatePoolEntry,
)
from apps.platform.models import ClientRecord, Conversation, Lead, Message, SavedSearch
from apps.skills.models import Skill
from apps.talent.models import (
    CaseStudy,
    PortfolioItem,
    ProofOfWork,
    Provider,
    ProviderSkill,
    SkillEvidence,
)
from apps.trust.models import Attempt, FraudSignal, Review, RiskProfile, SkillTest, VettingCase
from tests.factories import (
    MembershipFactory,
    OrganizationFactory,
    OrgRoleFactory,
    UserFactory,
    WorkspaceFactory,
)
from tests.spec08_helpers import active_contract, make_provider, sent_proposal

pytestmark = pytest.mark.django_db

QUERY_BUDGET = 12  # the busiest list endpoint measured 4 on an empty database


def _walk(patterns, prefix=""):
    for p in patterns:
        if isinstance(p, URLResolver):
            yield from _walk(p.url_patterns, prefix + str(p.pattern))
        else:
            yield prefix + str(p.pattern), p.callback


def _is_list(body) -> bool:
    if isinstance(body, dict) and body.get("success") is True:
        body = body.get("data")
    if isinstance(body, list):
        return True
    return isinstance(body, dict) and any(
        isinstance(body.get(k), list) for k in ("results", "items")
    )


def _candidates():
    for route, cb in _walk(get_resolver().url_patterns):
        cls = getattr(cb, "cls", None)
        actions = getattr(cb, "actions", None) or {}
        has_get = ("get" in actions) if actions else bool(cls and hasattr(cls, "get"))
        if not has_get or "<" in route or "(?P" in route:
            continue
        if route.startswith(("api/schema", "api/docs", "api/redoc")):
            continue
        yield "/" + route.replace("^", "").replace("$", "")


def _users():
    return {
        "staff": UserFactory(is_staff=True, is_superuser=True, role="platform_admin"),
        "client": UserFactory(),
        "freelancer": UserFactory(role="freelancer"),
    }


def discover_list_endpoints() -> dict[str, dict]:
    """url -> {"role": first role that got a list, "queries": most queries any role needed}."""
    users, found = _users(), {}
    for url in _candidates():
        for role, user in users.items():
            api = APIClient()
            api.force_authenticate(user)
            with CaptureQueriesContext(connection) as ctx:
                resp = api.get(url)
            assert resp.status_code < 500, f"{url} as {role}: {resp.status_code}"
            json_body = resp.status_code == 200 and "json" in resp.headers.get("Content-Type", "")
            if json_body and _is_list(resp.json()):
                row = found.setdefault(url, {"role": role, "queries": 0})
                row["queries"] = max(row["queries"], len(ctx))
    return found


def _row_count(body) -> int:
    if isinstance(body, dict) and body.get("success") is True:
        body = body.get("data")
    if isinstance(body, dict) and isinstance(body.get("columns"), list):  # the task board
        return sum(len(c["cards"]) for c in body["columns"])
    if isinstance(body, dict):
        keys = ("results", "items", "messages")
        body = next((body[k] for k in keys if isinstance(body.get(k), list)), [])
    return len(body)


def _count_rows(api, url) -> tuple[int, int]:
    """(queries, rows) of one GET."""
    with CaptureQueriesContext(connection) as ctx:
        resp = api.get(url)
    assert resp.status_code == 200, resp.content
    return len(ctx), _row_count(resp.json())


# ── growth: 1 row and 6 rows cost the same number of queries ─────────────────────
def _orgs(n):
    OrganizationFactory()


def _skills(n):
    from apps.skills.models import Skill

    Skill.objects.create(key=f"sk-{n}", name=f"Skill {n}")


def _notifications(n):
    from apps.platform.notify import notify

    notify(W["client"], "sweep.test", f"entity-{n}", {"title": "t", "body": "b"})


def _audit(n):
    from apps.core import audit

    audit.record("sweep.test", resource_type="sweep", resource_id=str(n))


def _runs(n):
    from apps.engine.models import EngineRun

    EngineRun.objects.create(engine="sweep.test", idem_key=f"k-{n}")


def _articles(n):
    from apps.helpcentre.models import HelpArticle

    HelpArticle.objects.create(slug=f"a-{n}", title_en=f"Article {n}")


def _tickets(n):
    from apps.platform.models import SupportTicket

    SupportTicket.objects.create(user=UserFactory(), subject=f"Ticket {n}")


def _users_rows(n):
    UserFactory()


W: dict = {}  # the world of the running test: staff, client, freelancer, provider, shared parents


def _world():
    W.clear()
    W.update(staff=_users()["staff"], client=UserFactory())
    W["freelancer"], W["provider"] = make_provider()


def _shared(key, make):
    if key not in W:
        W[key] = make()
    return W[key]


def _request(n, **kw):
    return ClientRequest.objects.create(
        owner_user=W["client"], reference=f"R-{n}", title=f"Brief {n}", owner_name="Owner", **kw
    )


def _project(n, **kw):
    kw.setdefault("state", "in_progress")
    return Project.objects.create(
        client_user=W["client"], provider=W["provider"], reference=f"PRJ-{n}",
        name=f"Project {n}", currency="EGP", **kw
    )  # fmt: skip


def _contract():
    return _shared("contract", lambda: active_contract(W["client"], W["freelancer"]))


def _the_project():
    return _shared("project", lambda: _project(0, contract=_contract()))


def _milestone(n, **kw):
    return Milestone.objects.create(
        project=_the_project(), name=f"M{n}", amount=Decimal("500"), currency="EGP",
        payment="funded", acceptance="pending", position=n, **kw
    )  # fmt: skip


def _the_milestone():
    return _shared("milestone", lambda: _milestone(0))


def _provider(n):
    return Provider.objects.create(
        provider_type="freelancer", slug=f"p-{n}-{uuid4().hex[:6]}", name=f"P{n}"
    )


def _order(user=None):
    return Order.objects.create(user=user, provider_name="Ada", engagement="Site")


def _invoice(n, user):
    return Invoice.objects.create(
        number=f"INV-{user.pk}-{n}", order=_order(user), client="Client", project="Site",
        amount=Decimal("10"), currency="EGP"
    )  # fmt: skip


def _org():
    """An organization the client belongs to with a role that can read and manage everything."""

    def make():
        org = OrganizationFactory(owner=W["client"])
        perms = ["finance.read", "finance.manage", "talentpool.manage", "talent.search"]
        role = OrgRoleFactory(organization=org, permissions=perms)
        MembershipFactory(user=W["client"], organization=org, role=role)
        W["org_role"] = role
        return org

    return _shared("org", make)


def _my_org(n):
    org = OrganizationFactory(owner=W["client"], name=f"Mine {n}")
    role = OrgRoleFactory(organization=org)
    MembershipFactory(user=W["client"], organization=org, role=role, is_primary=False)
    WorkspaceFactory(organization=org, name=f"WS {n}")


def _org_member(n):
    org = _org()
    MembershipFactory(user=UserFactory(), organization=org, role=W["org_role"], is_primary=False)


def _conversation(n):
    c = Conversation.objects.create(title=f"Thread {n}")
    c.members.add(W["client"])
    Message.objects.create(conversation=c, sender=W["client"], body="hi", seq=1)


def _ai_message(n):
    conv = _shared(
        "ai", lambda: AIConversation.objects.create(user=W["client"], surface="assistant")
    )
    AIMessage.objects.create(user=W["client"], conversation=conv, role="user", content=f"m{n}")


def _estimate_request(n):
    solution = Solution.objects.create(slug=f"sol-{n}", title=f"Solution {n}")
    req = SolutionEstimateRequest.objects.create(
        solution=solution, client=W["client"], deadline=timezone.now() + timedelta(days=3)
    )
    req.invited.add(W["provider"])


def _team_request(n):
    solution = Solution.objects.create(slug=f"tsol-{n}", title=f"Solution {n}")
    TeamRequest.objects.create(client=W["client"], solution=solution, budget=1000, currency="EGP")


def _match_request(n):
    return MatchRequest.objects.create(user=W["client"], status="searching")


def _match_invite(n):
    mr = _match_request(n)
    MatchInvite.objects.create(match_request=mr, provider=W["provider"])


def _portfolio(n):
    PortfolioItem.objects.create(provider=W["provider"], title=f"Item {n}")


def _case_study(n):
    CaseStudy.objects.create(provider=W["provider"], title=f"Case {n}")


def _provider_skill(n):
    skill = Skill.objects.create(key=f"ps-{n}", name=f"Skill {n}")
    ps = ProviderSkill.objects.create(provider=W["provider"], skill=skill)
    SkillEvidence.objects.create(provider_skill=ps, evidence_type="link", label="proof")


def _service(n):
    svc = Service.objects.create(provider=W["provider"], slug=f"svc-{n}", title=f"Service {n}")
    ServicePackage.objects.create(service=svc, tier="basic", name="Basic")
    ServiceAddon.objects.create(service=svc, label="Extra")


def _lead(n):
    Lead.objects.create(owner_user=W["freelancer"], name=f"Lead {n}")


def _client_record(n):
    ClientRecord.objects.create(owner_user=W["freelancer"], name=f"Client {n}")


def _proposal(n):
    sent_proposal(_request(n), W["freelancer"])


def _org_proposal(n):
    _proposal(n)


def _retainer(n):
    Retainer.objects.create(provider=W["provider"], client_name=f"C{n}")


def _saved_search(n):
    SavedSearch.objects.create(user=W["freelancer"], kind="request", name=f"S{n}")


def _interview(n):
    InterviewSchedule.objects.create(client=W["client"], provider=W["provider"])


def _acceptance(n):
    doc = PolicyDocument.objects.create(policy_type=f"acc-{n}")
    version = PolicyVersion.objects.create(document=doc, semantic_version="1.0")
    PolicyAcceptance.objects.create(user=W["client"], version=version)


def _policy_document(n):
    PolicyDocument.objects.create(policy_type=f"doc-{n}")


def _breach(n):
    BreachIncident.objects.create()


def _privacy_request(n, user="client"):
    PrivacyRequest.objects.create(user=W[user], request_type="access")


def _processor(n):
    Processor.objects.create(legal_name=f"Proc {n}", service_name="svc", category="hosting")


def _consent(n):
    ConsentRecord.objects.create(user=W["client"], purpose=f"purpose-{n}")


def _data_export(n):
    DataExportRequest.objects.create(user=W["client"])


def _deletion_request(n):
    AccountDeletionRequest.objects.create(user=W["client"])


def _proof_of_work(n):
    ProofOfWork.objects.create(
        provider=W["provider"], title=f"Proof {n}", visibility="public", verified=True
    )


def _dispute(n):
    Dispute.objects.create(project=_the_project(), opened_by=W["client"], reason="late")


def _eligible_milestone(n):
    _milestone(n)


def _integration(n):
    Integration.objects.create(organization=_org(), external_id=f"i-{n}", name=f"Tool {n}")


def _contract_row(n):
    active_contract(W["client"], W["freelancer"], title=f"Contract {n}")


def _payment_link(n):
    PaymentLink.objects.create(
        owner=W["client"], token=f"tok-{n}", title=f"Link {n}", amount=Decimal("10")
    )


def _payout_destination(n):
    PayoutDestination.objects.create(user=W["client"])


def _payment(n):
    PaymentIntent.objects.create(user=W["client"], reference=f"PI-{n}")


def _credit(n):
    Credit.objects.create(user=W["client"], reference=f"CR-{n}")


def _payout(n):
    Payout.objects.create(provider_name="Ada", reference=f"PO-{n}")


def _refund(n):
    Refund.objects.create(reference=f"RF-{n}")


def _client_invoice(n):
    _invoice(n, W["client"])


def _freelancer_invoice(n):
    _invoice(n, W["freelancer"])


def _refund_case(n):
    RefundCase.objects.create(user=W["client"])


def _chargeback(n):
    Chargeback.objects.create()


def _attempt(n):
    skill = Skill.objects.create(key=f"at-{n}", name=f"Skill {n}")
    test = SkillTest.objects.create(skill=skill, title=f"Test {n}")
    Attempt.objects.create(
        user=W["client"], test=test, started_at=timezone.now(),
        expires_at=timezone.now() + timedelta(hours=1)
    )  # fmt: skip


def _skill_test(n):
    skill = Skill.objects.create(key=f"st-{n}", name=f"Skill {n}")
    SkillTest.objects.create(skill=skill, title=f"Test {n}", is_active=True)


def _verification(n):
    # one case per tier: the pair (user, tier) is unique
    VerificationCase.objects.create(user=W["client"], tier=f"tier-{n}")


def _staff_verification(n):
    VerificationCase.objects.create(user=UserFactory(), tier="identity", status="pending")


def _maker_checker(n):
    MakerChecker.objects.create(action=f"act-{n}", maker=UserFactory())


def _intent(n):
    PaymentIntent.objects.create(reference=f"SPI-{n}")


def _ledger(n):
    tx = LedgerTransaction.objects.create(reference=f"LT-{n}")
    acct = _shared("acct", lambda: LedgerAccount.objects.create(code="CASH", type="asset"))
    LedgerEntry.objects.create(transaction=tx, account=acct)


def _mismatch(n):
    run = _shared("run", lambda: ReconciliationRun.objects.create())
    ReconciliationMismatch.objects.create(run=run, mismatch_type="missing")


def _staff_order(n):
    _order()


def _payout_batch(n):
    user = UserFactory()
    batch = PayoutBatch.objects.create(reference=f"PB-{n}", maker=UserFactory())
    dest = PayoutDestination.objects.create(user=user)
    PayoutBatchItem.objects.create(
        batch=batch, provider_user=user, destination=dest, amount=Decimal("5"), reference=f"PBI-{n}"
    )


def _risk_profile(n):
    RiskProfile.objects.create(user=UserFactory())


def _fraud_signal(n):
    FraudSignal.objects.create(subject_id=f"s-{n}", signal="velocity", weight=5)


def _referral(n):
    referrer, referred = UserFactory(), UserFactory()
    code = ReferralCode.objects.create(user=referrer, code=f"REF{n}")
    Referral.objects.create(code=code, referrer=referrer, referred=referred, status="held")


def _held_review(n):
    Review.objects.create(status="held", author_name="A", body="fine work")


def _review_service(n):
    Service.objects.create(
        provider=W["provider"], slug=f"rev-{n}", title=f"Service {n}", status="review"
    )


def _vetting(n):
    VettingCase.objects.create(provider=_provider(n))


def _staff_brief(n):
    _request(n)


def _staff_contract(n):
    active_contract(UserFactory(), W["freelancer"], title=f"Contract {n}")


# url -> (role, make(n)). The role must be able to read the endpoint (see discover_list_endpoints).
GROWTH = {
    "/api/v1/staff/organizations": ("staff", _orgs),
    "/api/v1/staff/users": ("staff", _users_rows),
    "/api/v1/staff/audit": ("staff", _audit),
    "/api/v1/staff/engine-runs": ("staff", _runs),
    "/api/v1/staff/help/articles": ("staff", _articles),
    "/api/v1/staff/support/tickets": ("staff", _tickets),
    "/api/v1/skills": ("client", _skills),
    "/api/v1/platform/notifications": ("client", _notifications),
    "/api/v1/account/deletion-request": ("client", _deletion_request),
    "/api/v1/ai/messages": ("client", _ai_message),
    "/api/v1/buying/estimate-requests/invited": ("freelancer", _estimate_request),
    "/api/v1/buying/team-requests": ("client", _team_request),
    "/api/v1/chargebacks": ("staff", _chargeback),
    "/api/v1/contracts": ("client", _contract_row),
    "/api/v1/discovery/match-invites": ("freelancer", _match_invite),
    "/api/v1/discovery/match-requests": ("client", _match_request),
    "/api/v1/finance/payment-links": ("client", _payment_link),
    "/api/v1/finance/payout-destinations": ("client", _payout_destination),
    "/api/v1/freelancer/case-studies": ("freelancer", _case_study),
    "/api/v1/freelancer/clients": ("freelancer", _client_record),
    "/api/v1/freelancer/invoices": ("freelancer", _freelancer_invoice),
    "/api/v1/freelancer/leads": ("freelancer", _lead),
    "/api/v1/freelancer/opportunities": ("freelancer", lambda n: _request(n, status="matching")),
    "/api/v1/freelancer/portfolio": ("freelancer", _portfolio),
    "/api/v1/freelancer/projects": ("freelancer", _project),
    "/api/v1/freelancer/proposals": ("freelancer", _proposal),
    "/api/v1/freelancer/retainers": ("freelancer", _retainer),
    "/api/v1/freelancer/saved-searches": ("freelancer", _saved_search),
    "/api/v1/freelancer/services": ("freelancer", _service),
    "/api/v1/freelancer/skills": ("freelancer", _provider_skill),
    "/api/v1/interviews": ("client", _interview),
    "/api/v1/legal/acceptances": ("client", _acceptance),
    "/api/v1/legal/documents": ("client", _policy_document),
    "/api/v1/legal/operator/breaches": ("staff", _breach),
    "/api/v1/legal/operator/privacy-requests": ("staff", lambda n: _privacy_request(n)),
    "/api/v1/legal/operator/processors": ("staff", _processor),
    "/api/v1/memberships": ("client", _my_org),
    "/api/v1/org/disputes": ("client", _dispute),
    "/api/v1/org/integrations": ("client", _integration),
    "/api/v1/org/members": ("client", _org_member),
    "/api/v1/org/projects": ("client", _project),
    "/api/v1/org/proposals": ("client", _org_proposal),
    "/api/v1/org/requests": ("client", _request),
    "/api/v1/organizations": ("client", _my_org),
    "/api/v1/platform/contracts": ("client", _contract_row),
    "/api/v1/platform/conversations": ("client", _conversation),
    "/api/v1/platform/credits": ("client", _credit),
    "/api/v1/platform/history": ("client", _client_invoice),
    "/api/v1/platform/invoices": ("client", _client_invoice),
    "/api/v1/platform/payments": ("client", _payment),
    "/api/v1/platform/payouts": ("client", _payout),
    "/api/v1/platform/refunds": ("client", _refund),
    "/api/v1/privacy/consents": ("client", _consent),
    "/api/v1/privacy/export": ("client", _data_export),
    "/api/v1/privacy/requests": ("client", _privacy_request),
    "/api/v1/proof-of-work": ("client", _proof_of_work),
    "/api/v1/refunds": ("client", _refund_case),
    "/api/v1/staff/briefs": ("staff", _staff_brief),
    "/api/v1/staff/contracts": ("staff", _staff_contract),
    "/api/v1/staff/disputes": ("staff", _dispute),
    "/api/v1/staff/finance/approvals": ("staff", _maker_checker),
    "/api/v1/staff/finance/intents": ("staff", _intent),
    "/api/v1/staff/finance/ledger": ("staff", _ledger),
    "/api/v1/staff/finance/mismatches": ("staff", _mismatch),
    "/api/v1/staff/finance/orders": ("staff", _staff_order),
    "/api/v1/staff/finance/payout-batches": ("staff", _payout_batch),
    "/api/v1/staff/finance/refunds": ("staff", _refund_case),
    "/api/v1/staff/fraud/profiles": ("staff", _risk_profile),
    "/api/v1/staff/fraud/signals": ("staff", _fraud_signal),
    "/api/v1/staff/growth/referrals": ("staff", _referral),
    "/api/v1/staff/moderation/content": ("staff", _held_review),
    "/api/v1/staff/moderation/services": ("staff", _review_service),
    "/api/v1/staff/verifications": ("staff", _staff_verification),
    "/api/v1/staff/vetting": ("staff", _vetting),
    "/api/v1/trust/attempts": ("client", _attempt),
    "/api/v1/trust/disputes": ("client", _dispute),
    "/api/v1/trust/disputes/eligible": ("client", _eligible_milestone),
    "/api/v1/trust/skill-tests": ("client", _skill_test),
    "/api/v1/platform/reviews": ("client", lambda n: _project(n, state="accepted")),
    "/api/v1/trust/verification-status": ("client", _verification),
    "/api/v1/workspaces": ("client", _my_org),
}

# Covered elsewhere or empty by design. Each needs a reason a reviewer can check.
_ELSEWHERE = "growth tested in tests/integration/test_observability.py (flat count 1 vs 6 rows)"
NOT_GROWTH_TESTED = {
    "/api/v1/services": _ELSEWHERE,
    "/api/v1/solutions": _ELSEWHERE,
    "/api/v1/teams": _ELSEWHERE,
    "/api/v1/providers": _ELSEWHERE,
    "/api/v1/ai/suggestions": "at most 4 rule-made items from counts, not one per row",
    "/api/v1/freelancer/profile-strength": "one score for one profile, not one item per row",
    "/api/v1/verifications": "always the 5 fixed VERIFICATION_CATALOG rows; a case only edits one",
    "/api/v1/reviews": "ReviewsListView answers an empty page by design, it reads no table",
    "/api/v1/search": "query-driven search; its rows come from the search index",
}
LIST_ENDPOINTS = frozenset(
    {
        "/api/v1/account/deletion-request",
        "/api/v1/ai/messages",
        "/api/v1/ai/suggestions",
        "/api/v1/buying/estimate-requests/invited",
        "/api/v1/buying/team-requests",
        "/api/v1/chargebacks",
        "/api/v1/contracts",
        "/api/v1/discovery/match-invites",
        "/api/v1/discovery/match-requests",
        "/api/v1/finance/payment-links",
        "/api/v1/finance/payout-destinations",
        "/api/v1/freelancer/case-studies",
        "/api/v1/freelancer/clients",
        "/api/v1/freelancer/invoices",
        "/api/v1/freelancer/leads",
        "/api/v1/freelancer/opportunities",
        "/api/v1/freelancer/portfolio",
        "/api/v1/freelancer/profile-strength",
        "/api/v1/freelancer/projects",
        "/api/v1/freelancer/proposals",
        "/api/v1/freelancer/retainers",
        "/api/v1/freelancer/saved-searches",
        "/api/v1/freelancer/services",
        "/api/v1/freelancer/skills",
        "/api/v1/interviews",
        "/api/v1/legal/acceptances",
        "/api/v1/legal/documents",
        "/api/v1/legal/operator/breaches",
        "/api/v1/legal/operator/privacy-requests",
        "/api/v1/legal/operator/processors",
        "/api/v1/memberships",
        "/api/v1/org/disputes",
        "/api/v1/org/integrations",
        "/api/v1/org/members",
        "/api/v1/org/projects",
        "/api/v1/org/proposals",
        "/api/v1/org/requests",
        "/api/v1/organizations",
        "/api/v1/platform/contracts",
        "/api/v1/platform/conversations",
        "/api/v1/platform/credits",
        "/api/v1/platform/history",
        "/api/v1/platform/invoices",
        "/api/v1/platform/notifications",
        "/api/v1/platform/payments",
        "/api/v1/platform/payouts",
        "/api/v1/platform/refunds",
        "/api/v1/platform/reviews",
        "/api/v1/privacy/consents",
        "/api/v1/privacy/export",
        "/api/v1/privacy/requests",
        "/api/v1/proof-of-work",
        "/api/v1/providers",
        "/api/v1/refunds",
        "/api/v1/reviews",
        "/api/v1/search",
        "/api/v1/services",
        "/api/v1/skills",
        "/api/v1/solutions",
        "/api/v1/staff/audit",
        "/api/v1/staff/briefs",
        "/api/v1/staff/contracts",
        "/api/v1/staff/disputes",
        "/api/v1/staff/engine-runs",
        "/api/v1/staff/finance/approvals",
        "/api/v1/staff/finance/intents",
        "/api/v1/staff/finance/ledger",
        "/api/v1/staff/finance/mismatches",
        "/api/v1/staff/finance/orders",
        "/api/v1/staff/finance/payout-batches",
        "/api/v1/staff/finance/refunds",
        "/api/v1/staff/fraud/profiles",
        "/api/v1/staff/fraud/signals",
        "/api/v1/staff/growth/referrals",
        "/api/v1/staff/help/articles",
        "/api/v1/staff/moderation/content",
        "/api/v1/staff/moderation/services",
        "/api/v1/staff/organizations",
        "/api/v1/staff/support/tickets",
        "/api/v1/staff/users",
        "/api/v1/staff/verifications",
        "/api/v1/staff/vetting",
        "/api/v1/teams",
        "/api/v1/trust/attempts",
        "/api/v1/trust/disputes",
        "/api/v1/trust/disputes/eligible",
        "/api/v1/trust/skill-tests",
        "/api/v1/trust/verification-status",
        "/api/v1/verifications",
        "/api/v1/workspaces",
    }
)


_found: dict = {}


def endpoints() -> dict[str, dict]:
    if not _found:
        _found.update(discover_list_endpoints())
    return _found


def test_the_sweep_finds_exactly_the_known_list_endpoints():
    found = set(endpoints())
    assert found == LIST_ENDPOINTS, (
        "a list endpoint appeared or went away. Add it to LIST_ENDPOINTS, and to GROWTH with a "
        f"seed if its rows can be made here. New: {sorted(found - LIST_ENDPOINTS)}. "
        f"Gone: {sorted(LIST_ENDPOINTS - found)}"
    )


def test_every_list_endpoint_has_a_query_budget():
    over = {u: r["queries"] for u, r in endpoints().items() if r["queries"] > QUERY_BUDGET}
    assert over == {}, f"list endpoints over {QUERY_BUDGET} queries: {over}"


def test_every_list_endpoint_has_a_growth_test_or_a_reason():
    assert not set(GROWTH) & set(NOT_GROWTH_TESTED)
    assert set(GROWTH) | set(NOT_GROWTH_TESTED) == LIST_ENDPOINTS


def _check_growth(role, make, url_of):
    """Seed 1 row, then 5 more. The same user must see more rows and cost the same queries."""
    api = APIClient()
    api.force_authenticate(W[role])
    make(1)
    url = url_of()
    one, rows_one = _count_rows(api, url)
    for n in range(2, 7):
        make(n)
    six, rows_six = _count_rows(api, url)
    assert (
        rows_six > rows_one
    ), f"{url}: the seed adds no rows for {role} ({rows_one} -> {rows_six})"
    assert six == one, f"{url}: {one} queries for {rows_one} rows, {six} for {rows_six}"


# Real N+1s this sweep found: one extra query per row. Each is an xfail that must fail (strict), so
# fixing the endpoint turns the test red until its line is removed from here.
KNOWN_N_PLUS_ONE = {
    "/api/v1/freelancer/services": "one marketplace_moderation_decision query per service",
    "/api/v1/freelancer/skills": "one talent_skill_evidence query per provider skill",
    "/api/v1/interviews": "one realtime_call_room query per interview",
    "/api/v1/legal/documents": "one legal_policy_version query per document",
    "/api/v1/memberships": "one accounts_user query per membership",
    "/api/v1/org/projects": "one engagement_project_risk query per project",
    "/api/v1/platform/reviews": "one engagement_project_outcome query per project",
    "/api/v1/staff/moderation/content": "one content_moderation_decision query per review",
    "/api/v1/trust/disputes": "evidence and proposal queries, one each per dispute",
    "/api/v1/trust/verification-status": "one trust_verification_decision query per case",
}


def _growth_params(table, known=()):
    return [
        (
            pytest.param(
                u, marks=pytest.mark.xfail(strict=True, raises=AssertionError, reason=known[u])
            )
            if u in known
            else u
        )
        for u in sorted(table)
    ]


@pytest.mark.parametrize("url", _growth_params(GROWTH, KNOWN_N_PLUS_ONE))
def test_growth_one_row_and_six_rows_cost_the_same_queries(url):
    _world()
    role, make = GROWTH[url]
    _check_growth(role, make, lambda: url)


# ── list routes with path parameters ─────────────────────────────────────────────
def _expert():
    from apps.marketplace.models import Expert

    return _shared(
        "expert", lambda: Expert.objects.create(provider=W["provider"], slug="ex", name="E")
    )


def _thread():
    def make():
        c = Conversation.objects.create(title="T")
        c.members.add(W["client"])
        return c

    return _shared("thread", make)


PATH_PARAMS = {
    "org_uuid": lambda: _org().uuid,
    "project_id": lambda: _the_project().uuid,
    "contract_id": lambda: _contract().uuid,
    "milestone_id": lambda: _the_milestone().uuid,
    "expert_uuid": lambda: _expert().uuid,
    "thread_id": lambda: _thread().uuid,
    "pack_id": lambda: _shared(
        "pack", lambda: HandoverPack.objects.create(project=_the_project())
    ).uuid,
}


def _path_routes():
    for route, cb in _walk(get_resolver().url_patterns):
        cls = getattr(cb, "cls", None)
        actions = getattr(cb, "actions", None) or {}
        has_get = ("get" in actions) if actions else bool(cls and hasattr(cls, "get"))
        if has_get and actions.get("get") != "retrieve" and ("<" in route or "(?P" in route):
            yield "/" + route.replace("^", "").replace("$", "")


def _fill(route):
    return re.sub(r"<\w+:(\w+)>", lambda m: str(PATH_PARAMS[m.group(1)]()), route)


def _is_listing(body) -> bool:
    """`_is_list`, plus the two path routes that answer a task board or a message thread."""
    if isinstance(body, dict) and body.get("success") is True:
        body = body.get("data")
    if not isinstance(body, dict):
        return _is_list(body)
    thread = isinstance(body.get("messages"), list) and "page" in body
    return _is_list(body) or isinstance(body.get("columns"), list) or thread


def discover_path_list_endpoints():
    """Every GET route with a path parameter that the world can fill, and what it answers."""
    _world()
    found, unseeded = {}, set()
    for route in _path_routes():
        if any(n not in PATH_PARAMS for n in re.findall(r"<\w+:(\w+)>", route)) or "(?P" in route:
            unseeded.add(route)
            continue
        url = _fill(route)
        for role in ("staff", "client", "freelancer"):
            api = APIClient()
            api.force_authenticate(W[role])
            with CaptureQueriesContext(connection) as ctx:
                resp = api.get(url)
            assert resp.status_code < 500, f"{url} as {role}: {resp.status_code}"
            json_body = resp.status_code == 200 and "json" in resp.headers.get("Content-Type", "")
            if json_body and _is_listing(resp.json()):
                row = found.setdefault(route, {"role": role, "queries": 0})
                row["queries"] = max(row["queries"], len(ctx))
    return found, unseeded


def _timesheet(n):
    Timesheet.objects.create(contract=_contract(), week_start=date(2026, 1, 5) + timedelta(weeks=n))


def _submission(n):
    MilestoneSubmission.objects.create(milestone=_the_milestone(), number=n)


def _project_audit(n):
    audit.record("sweep.test", resource_type="project", resource_id=str(_the_project().uuid))


def _change_request(n):
    ChangeRequest.objects.create(project=_the_project(), title=f"CR {n}")


def _recap(n):
    ProjectMeetingRecap.objects.create(project=_the_project())


def _risk(n):
    ProjectRisk.objects.create(project=_the_project(), title=f"Risk {n}")


def _task(n):
    col = _shared("col", lambda: TaskColumn.objects.create(project=_the_project(), name="Todo"))
    Task.objects.create(column=col, title=f"Task {n}", position=n)


def _slot(n):
    start = timezone.now() + timedelta(days=1, hours=n)
    ConsultationSlot.objects.create(expert=_expert(), start=start, end=start + timedelta(hours=1))


def _policy(n):
    ApprovalPolicy.objects.create(organization=_org(), threshold=Decimal(n))


def _approval(n):
    ApprovalRequest.objects.create(
        organization=_org(), reference=f"REF-{n}", amount=Decimal("5"), currency="EGP"
    )


def _budget(n):
    Budget.objects.create(organization=_org(), scope="org", name=f"B{n}", amount=Decimal("100"))


def _pool(n):
    PrivatePoolEntry.objects.create(organization=_org(), provider=_provider(n))


def _thread_message(n):
    Message.objects.create(conversation=_thread(), sender=W["client"], body="hi", seq=n)


PATH_GROWTH = {
    "/api/v1/organizations/<uuid:org_uuid>/members": ("client", _org_member),
    "/api/v1/organizations/<uuid:org_uuid>/approval-policies": ("client", _policy),
    "/api/v1/organizations/<uuid:org_uuid>/approvals": ("client", _approval),
    "/api/v1/organizations/<uuid:org_uuid>/budgets": ("client", _budget),
    "/api/v1/organizations/<uuid:org_uuid>/private-pool": ("client", _pool),
    "/api/v1/organizations/<uuid:org_uuid>/private-pool/search": ("client", _pool),
    "/api/v1/contracts/<uuid:contract_id>/timesheets": ("client", _timesheet),
    "/api/v1/engagement/milestones/<uuid:milestone_id>": ("client", _submission),
    "/api/v1/projects/<uuid:project_id>/activity": ("client", _project_audit),
    "/api/v1/projects/<uuid:project_id>/change-requests": ("client", _change_request),
    "/api/v1/projects/<uuid:project_id>/meeting-recaps": ("client", _recap),
    "/api/v1/projects/<uuid:project_id>/risks": ("client", _risk),
    "/api/v1/projects/<uuid:project_id>/tasks": ("client", _task),
    "/api/v1/consultations/experts/<uuid:expert_uuid>/slots": ("client", _slot),
    "/api/v1/platform/thread/<uuid:thread_id>": ("client", _thread_message),
}
# The busiest path route, /projects/<id>/activity, measured 15 on a project with a contract; its
# count does not grow with rows (see the growth test).
PATH_QUERY_BUDGET = 16
PATH_NOT_GROWTH_TESTED: dict[str, str] = {}
PATH_LIST_ENDPOINTS = frozenset(PATH_GROWTH) | frozenset(PATH_NOT_GROWTH_TESTED)
# Exclusion: GET routes whose path object this file does not seed (a token, slug, reference or an
# id of a run, file, upload, invoice, offering and so on). They are detail, action, file and public
# page routes. The sweep cannot say whether any of them lists rows; only two might, and they need
# a seeded parent first: staff/verifications/<uuid>/evidence and files/uploads/<id>/parts.
PATH_UNSEEDED = frozenset(
    {
        "/api/v1/account/deletion-request/<str:request_id>",
        "/api/v1/ai/runs/<uuid:run_id>",
        "/api/v1/ai/runs/<uuid:run_id>/stream",
        "/api/v1/buying/estimate-requests/<uuid:request_uuid>",
        "/api/v1/buying/team-requests/<uuid:request_uuid>/invoice",
        "/api/v1/calls/rooms/<uuid:room_id>",
        "/api/v1/consultations/<str:reference>",
        "/api/v1/discovery/<str:item_id>",
        "/api/v1/discovery/match-requests/<uuid:request_id>",
        "/api/v1/files/<uuid:file_id>/download",
        "/api/v1/files/content/<str:token>",
        "/api/v1/files/uploads/<uuid:upload_id>/parts",
        "/api/v1/finance/invoices/<uuid:invoice_id>/html",
        "/api/v1/finance/invoices/<uuid:invoice_id>/pdf",
        "/api/v1/finance/payment-intents/<uuid:intent_id>",
        "/api/v1/finance/payment-links/<str:token>",
        "/api/v1/finance/payment-links/status/<uuid:intent_id>",
        "/api/v1/freelancer/proposals/<uuid:proposal_id>",
        "/api/v1/freelancer/services/<uuid:service_id>",
        "/api/v1/help/articles/<slug:slug>",
        "/api/v1/legal/documents/<str:policy_type>/current",
        "/api/v1/legal/documents/<str:policy_type>/versions/<str:version>",
        "/api/v1/legal/operator/breaches/<str:incident_id>/transition",
        "/api/v1/notifications/unsubscribe/<str:token>",
        "/api/v1/offerings/expert/<uuid:expert_id>",
        "/api/v1/offerings/service/<slug:slug>",
        "/api/v1/offerings/solution/<slug:slug>",
        "/api/v1/offerings/talent/<slug:slug>",
        "/api/v1/offerings/team/<uuid:team_id>",
        "/api/v1/org/requests/<uuid:request_id>",
        "/api/v1/org/sections/<str:persona>/<str:key>",
        "/api/v1/privacy/export/<str:export_id>",
        "/api/v1/privacy/export/<str:export_id>/download",
        "/api/v1/privacy/requests/<str:request_id>",
        "/api/v1/providers/<uuid:provider_id>",
        "/api/v1/refunds/<str:refund_id>",
        "/api/v1/seo/landing/<slug:skill>/<slug:city>",
        "/api/v1/seo/meta/<slug:kind>/<str:ident>",
        "/api/v1/seo/sector/<slug:category>/<slug:industry>",
        "/api/v1/seo/sitemap/<slug:kind>/<int:page>",
        "/api/v1/staff/verifications/(?P<uuid>[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
        "[0-9a-fA-F]{4}-[0-9a-fA-F]{12})/evidence",
        "/api/v1/trust/attempts/<uuid:uuid>",
        "/api/v1/trust/disputes/<uuid:uuid>",
    }
)

_path_found: dict = {}


def path_endpoints():
    if not _path_found:
        found, unseeded = discover_path_list_endpoints()
        _path_found.update(found=found, unseeded=unseeded)
    return _path_found


def test_the_sweep_finds_exactly_the_known_path_list_endpoints():
    found = set(path_endpoints()["found"])
    assert (
        found == PATH_LIST_ENDPOINTS
    ), f"New: {sorted(found - PATH_LIST_ENDPOINTS)}. Gone: {sorted(PATH_LIST_ENDPOINTS - found)}"


def test_the_unseeded_path_routes_are_exactly_the_documented_ones():
    unseeded = path_endpoints()["unseeded"]
    assert (
        unseeded == PATH_UNSEEDED
    ), f"New: {sorted(unseeded - PATH_UNSEEDED)}. Gone: {sorted(PATH_UNSEEDED - unseeded)}"


def test_every_path_list_endpoint_has_a_query_budget():
    found = path_endpoints()["found"]
    over = {u: r["queries"] for u, r in found.items() if r["queries"] > PATH_QUERY_BUDGET}
    assert over == {}, f"path list endpoints over {PATH_QUERY_BUDGET} queries: {over}"


@pytest.mark.parametrize("route", sorted(PATH_GROWTH))
def test_path_growth_one_row_and_six_rows_cost_the_same_queries(route):
    _world()
    role, make = PATH_GROWTH[route]
    _check_growth(role, make, lambda: _fill(route))
