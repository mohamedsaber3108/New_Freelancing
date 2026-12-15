"""Spec 13 task 9: a query-count test for every list endpoint.

The sweep walks the URL resolver, calls every GET route without path parameters as three kinds
of user (staff, client, freelancer) and keeps the ones whose answer is a list (`results`, `items`
or a bare list). That is the list of list endpoints. Then:

1. `test_the_sweep_finds_exactly_the_known_list_endpoints` compares the walk with the pinned
   LIST_ENDPOINTS (90). A new list endpoint fails it until someone adds it on purpose, and a
   broken walk cannot pass for "no list endpoints".
2. `test_every_list_endpoint_has_a_query_budget` measures every one of them and fails when one
   uses more than QUERY_BUDGET queries.
3. `test_growth_*` checks that 1 row and 6 rows cost the same number of queries for the
   endpoints in GROWTH (the other 82 are bounded by the budget test only; the seven in
   NOT_GROWTH_TESTED have a growth test or budget test elsewhere).

shortcut: path-parameter list routes (for example /projects/<id>/tasks) are not walked, and the
endpoints outside GROWTH are checked for the budget on an empty database. Add a seed to GROWTH
when an N+1 is suspected.
"""

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import URLResolver, get_resolver
from rest_framework.test import APIClient

from tests.factories import OrganizationFactory, UserFactory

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


def _count(api, url) -> int:
    with CaptureQueriesContext(connection) as ctx:
        resp = api.get(url)
    assert resp.status_code == 200, resp.content
    return len(ctx)


# ── growth: 1 row and 6 rows cost the same number of queries ─────────────────────
def _orgs(n):
    OrganizationFactory()


def _skills(n):
    from apps.skills.models import Skill

    Skill.objects.create(key=f"sk-{n}", name=f"Skill {n}")


def _notifications(n):
    from apps.platform.notify import notify

    notify(_GROWTH_USER["u"], "sweep.test", f"entity-{n}", {"title": "t", "body": "b"})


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


_GROWTH_USER: dict = {}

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
}

# Covered elsewhere or empty by design. Each needs a reason a reviewer can check.
_ELSEWHERE = "growth tested in tests/integration/test_observability.py (flat count 1 vs 6 rows)"
NOT_GROWTH_TESTED = {
    "/api/v1/services": _ELSEWHERE,
    "/api/v1/solutions": _ELSEWHERE,
    "/api/v1/teams": _ELSEWHERE,
    "/api/v1/providers": _ELSEWHERE,
    "/api/v1/memberships": "query budget in test_observability.test_organization_lists_query_count",
    "/api/v1/organizations": "query budget in test_observability.test_organization_lists_query_count",
    "/api/v1/workspaces": "query budget in test_observability.test_organization_lists_query_count",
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


def test_every_growth_entry_is_a_known_list_endpoint():
    assert set(GROWTH) <= LIST_ENDPOINTS and set(NOT_GROWTH_TESTED) <= LIST_ENDPOINTS


@pytest.mark.parametrize("url", sorted(GROWTH))
def test_growth_one_row_and_six_rows_cost_the_same_queries(url):
    role, make = GROWTH[url]
    users = _users()
    _GROWTH_USER["u"] = users[role]
    api = APIClient()
    api.force_authenticate(users[role])
    make(1)
    one = _count(api, url)
    for n in range(2, 7):
        make(n)
    assert _count(api, url) == one, f"{url}: queries grow with rows"
