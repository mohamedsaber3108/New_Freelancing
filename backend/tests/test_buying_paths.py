"""Spec 11 tasks 4-6: solution estimates, consultation booking and metering, squad builder."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.buying import services
from apps.buying.models import ConsultationBooking, ConsultationSlot, Estimate, TeamRequest
from apps.marketplace.models import ConsultationType, Expert, Solution, SolutionRole
from apps.talent.models import Provider
from tests.factories import UserFactory
from tests.payments_helpers import auth

API = "/api/v1"


def _provider(slug, rate=None, title="", rating=4.0, currency="USD"):
    return Provider.objects.create(
        owner_user=UserFactory(),
        provider_type="freelancer",
        slug=slug,
        name=slug.title(),
        title=title,
        rating=rating,
        hourly_rate_amount=rate,
        currency=currency,
    )


def _solution(**kw):
    return Solution.objects.create(
        slug=kw.pop("slug", "sol"), title="Store", status="published", duration_weeks=2, **kw
    )


# ── estimates ───────────────────────────────────────────────────────────────────────────────
@pytest.mark.django_db
class TestEstimates:
    def test_price_is_iqr_median(self):
        price, used = services.price_from([Decimal(x) for x in ("100", "110", "120", "130", "900")])
        assert price == Decimal("120.00") and used == 3

    def _open(self, client_user, providers, hours=48):
        sol = _solution()
        r = auth(client_user).post(
            f"{API}/buying/solutions/{sol.uuid}/estimate-requests",
            {"brief": "Shop", "deadlineHours": hours},
            format="json",
        )
        assert r.status_code == 201
        return r.json()["data"]["id"]

    def test_three_estimates_close_with_price_and_offer_first(self):
        client = UserFactory()
        provs = [_provider(f"p{i}") for i in range(4)]
        rid = self._open(client, provs)
        for p, amt in zip(provs[:3], ("1000", "1200", "5000")):
            r = auth(p.owner_user).post(
                f"{API}/buying/estimate-requests/{rid}/estimates",
                {"amount": amt, "days": 10, "currency": "EUR"},
                format="json",
            )
            assert r.status_code == 201
            assert r.json()["data"]["currency"] == "USD"  # caller currency is ignored
        data = auth(client).get(f"{API}/buying/estimate-requests/{rid}").json()["data"]
        assert data["status"] == "priced"
        assert data["price"]["sampleSize"] == 3 and data["price"]["amount"] == "1200.00"
        assert sorted(data["offeredFirst"]) == ["P0", "P1"]
        # closed: a fourth provider can no longer send one
        late = auth(provs[3].owner_user).post(
            f"{API}/buying/estimate-requests/{rid}/estimates",
            {"amount": "1", "days": 1},
            format="json",
        )
        assert late.status_code == 400

    def test_deadline_with_too_few_estimates_shows_no_price(self):
        client = UserFactory()
        provs = [_provider(f"q{i}") for i in range(3)]
        rid = self._open(client, provs)
        auth(provs[0].owner_user).post(
            f"{API}/buying/estimate-requests/{rid}/estimates",
            {"amount": "900", "days": 5},
            format="json",
        )
        from apps.buying.models import SolutionEstimateRequest

        SolutionEstimateRequest.objects.update(deadline=timezone.now() - timedelta(minutes=1))
        data = auth(client).get(f"{API}/buying/estimate-requests/{rid}").json()["data"]
        assert data["status"] == "not_enough" and "price" not in data and data["message"]

    def test_uninvited_and_others_cannot_see_or_estimate(self):
        client = UserFactory()
        _provider("r0")
        rid = self._open(client, [])
        outsider = UserFactory()
        assert auth(outsider).get(f"{API}/buying/estimate-requests/{rid}").status_code == 404
        r = auth(outsider).post(
            f"{API}/buying/estimate-requests/{rid}/estimates",
            {"amount": "5", "days": 1},
            format="json",
        )
        assert r.status_code == 404

    def test_provider_sees_invites_without_other_amounts(self):
        client = UserFactory()
        provs = [_provider(f"s{i}") for i in range(2)]
        self._open(client, provs)
        rows = (
            auth(provs[0].owner_user)
            .get(f"{API}/buying/estimate-requests/invited")
            .json()["data"]["results"]
        )
        assert len(rows) == 1 and "price" not in rows[0] and "received" not in rows[0]

    def test_estimate_once_per_provider(self):
        client = UserFactory()
        p = _provider("t0")
        rid = self._open(client, [p])
        url = f"{API}/buying/estimate-requests/{rid}/estimates"
        assert (
            auth(p.owner_user).post(url, {"amount": "5", "days": 1}, format="json").status_code
            == 201
        )
        assert (
            auth(p.owner_user).post(url, {"amount": "6", "days": 1}, format="json").status_code
            == 400
        )
        assert Estimate.objects.count() == 1

    def test_draft_solution_is_404(self):
        sol = Solution.objects.create(slug="d", title="D", status="draft")
        r = auth(UserFactory()).post(
            f"{API}/buying/solutions/{sol.uuid}/estimate-requests", {}, format="json"
        )
        assert r.status_code == 404


# ── consultations ───────────────────────────────────────────────────────────────────────────
@pytest.fixture
def expert(db):
    prov = _provider("expert")
    ex = Expert.objects.create(provider=prov, slug="ex", name="Dr Ex")
    ctype = ConsultationType.objects.create(
        expert=ex, label="Diagnosis", duration_minutes=60, price_amount=Decimal("120.00")
    )
    start = timezone.now() + timedelta(days=1)
    slot = ConsultationSlot.objects.create(expert=ex, start=start, end=start + timedelta(hours=1))
    return ex, ctype, slot


@pytest.mark.django_db
class TestConsultations:
    def _book(self, client, ctype, slot, metering="per_slot"):
        return auth(client).post(
            f"{API}/consultations/bookings",
            {
                "slotId": str(slot.uuid),
                "consultationTypeId": str(ctype.uuid),
                "metering": metering,
                "price": "1",
            },
            format="json",
        )

    def test_book_uses_server_price_and_takes_slot(self, expert):
        ex, ctype, slot = expert
        client = UserFactory()
        r = self._book(client, ctype, slot)
        assert r.status_code == 201
        d = r.json()["data"]
        assert d["price"] == {"amount": "120.00", "currency": "USD"}
        assert d["status"] == "pending_payment" and d["paymentRequired"] is True
        assert self._book(UserFactory(), ctype, slot).status_code == 400  # taken
        free = (
            auth(client)
            .get(f"{API}/consultations/experts/{ex.uuid}/slots")
            .json()["data"]["results"]
        )
        assert free == []

    def test_expert_cannot_book_own_slot(self, expert):
        ex, ctype, slot = expert
        assert self._book(ex.provider.owner_user, ctype, slot).status_code == 403

    def test_slot_create_only_by_owner_no_overlap(self, expert):
        ex, _, slot = expert
        body = {
            "expertId": str(ex.uuid),
            "start": (slot.start + timedelta(minutes=30)).isoformat(),
            "end": (slot.end + timedelta(minutes=30)).isoformat(),
        }
        assert (
            auth(UserFactory()).post(f"{API}/consultations/slots", body, format="json").status_code
            == 404
        )
        assert (
            auth(ex.provider.owner_user)
            .post(f"{API}/consultations/slots", body, format="json")
            .status_code
            == 400
        )
        body["start"] = (slot.end + timedelta(hours=1)).isoformat()
        body["end"] = (slot.end + timedelta(hours=2)).isoformat()
        assert (
            auth(ex.provider.owner_user)
            .post(f"{API}/consultations/slots", body, format="json")
            .status_code
            == 201
        )

    def test_per_minute_meter_bills_used_minutes_and_refunds_the_rest(self, expert):
        ex, ctype, slot = expert
        ref = self._book(UserFactory(), ctype, slot, "per_minute").json()["data"]["reference"]
        b = ConsultationBooking.objects.get(reference=ref)
        assert services.meter(b, 25) == (Decimal("50.00"), Decimal("70.00"))
        assert services.meter(b, 90) == (Decimal("120.00"), Decimal("0.00"))  # capped

    def test_per_slot_bills_full_price(self, expert):
        ex, ctype, slot = expert
        ref = self._book(UserFactory(), ctype, slot).json()["data"]["reference"]
        b = ConsultationBooking.objects.get(reference=ref)
        assert services.meter(b, 5) == (Decimal("120.00"), Decimal("0.00"))

    def test_unpaid_booking_cannot_be_completed(self, expert):
        ex, ctype, slot = expert
        ref = self._book(UserFactory(), ctype, slot).json()["data"]["reference"]
        r = auth(ex.provider.owner_user).post(
            f"{API}/consultations/{ref}/complete", {"actualMinutes": 30}, format="json"
        )
        assert r.status_code == 400

    def test_complete_then_recap_from_notes_only(self, expert):
        ex, ctype, slot = expert
        client = UserFactory()
        ref = self._book(client, ctype, slot, "per_minute").json()["data"]["reference"]
        services.confirm_paid(ConsultationBooking.objects.get(reference=ref).pk)
        r = auth(ex.provider.owner_user).post(
            f"{API}/consultations/{ref}/complete",
            {"actualMinutes": 30, "notes": ["Ship the MVP first", "  ", "Hire a designer"]},
            format="json",
        )
        assert r.status_code == 200 and r.json()["data"]["billed"] == "60.00"
        recap = auth(client).get(f"{API}/consultations/{ref}").json()["data"]
        assert recap["notes"] == ["Ship the MVP first", "Hire a designer"]
        assert recap["summary"] == "Ship the MVP first"
        assert recap["recommendations"] == [] and recap["nextSteps"] == []
        assert auth(UserFactory()).get(f"{API}/consultations/{ref}").status_code == 404

    def test_client_cancel_frees_the_slot(self, expert):
        ex, ctype, slot = expert
        client = UserFactory()
        ref = self._book(client, ctype, slot).json()["data"]["reference"]
        assert auth(UserFactory()).post(f"{API}/consultations/{ref}/cancel").status_code == 404
        assert auth(client).post(f"{API}/consultations/{ref}/cancel").status_code == 200
        assert self._book(UserFactory(), ctype, slot).status_code == 201


# ── squad builder ───────────────────────────────────────────────────────────────────────────
@pytest.mark.django_db
class TestSquad:
    def test_greedy_fills_roles_under_budget_and_reports_gaps(self):
        sol = _solution()
        SolutionRole.objects.create(solution=sol, role="Frontend developer", count=1)
        SolutionRole.objects.create(solution=sol, role="Product designer", count=1)
        SolutionRole.objects.create(solution=sol, role="Data scientist", count=1)
        _provider("fe", rate=Decimal("20"), title="Frontend developer")
        _provider("fe2", rate=Decimal("90"), title="Senior frontend developer")
        _provider("ds", rate=Decimal("10"), title="Product designer")
        _provider("norate", rate=None, title="Data scientist")
        _provider("eur", rate=Decimal("5"), title="Data scientist", currency="EUR")
        # 2 weeks x 40 h: fe = 1600, fe2 = 7200, ds = 800
        out = services.propose_squad(sol, Decimal("3000"), "USD")
        names = {a["role"]: a["name"] for a in out["assignments"]}
        assert names == {"Frontend developer": "Fe", "Product designer": "Ds"}
        assert out["gaps"] == ["Data scientist"]
        assert out["total"] == Decimal("2400.00")

    def test_same_person_is_not_used_twice(self):
        sol = _solution()
        SolutionRole.objects.create(solution=sol, role="Backend developer", count=2)
        _provider("be", rate=Decimal("10"), title="Backend developer")
        out = services.propose_squad(sol, Decimal("100000"), "USD")
        assert len(out["assignments"]) == 1 and out["gaps"] == ["Backend developer"]

    def test_team_request_saved_without_contract(self):
        sol = _solution()
        SolutionRole.objects.create(solution=sol, role="Frontend developer", count=1)
        _provider("fe", rate=Decimal("20"), title="Frontend developer")
        c = auth(UserFactory())
        r = c.post(
            f"{API}/buying/team-requests",
            {"solutionId": str(sol.uuid), "budget": "5000"},
            format="json",
        )
        assert r.status_code == 201
        assert r.json()["data"]["contract"] is None and r.json()["data"]["total"] == "1600.00"
        assert TeamRequest.objects.count() == 1
        assert (
            c.post(
                f"{API}/buying/squads/propose",
                {"solutionId": str(sol.uuid), "budget": "0"},
                format="json",
            ).status_code
            == 400
        )

    def test_solution_without_duration_is_refused(self):
        sol = Solution.objects.create(slug="nod", title="N", status="published", duration_weeks=0)
        r = auth(UserFactory()).post(
            f"{API}/buying/squads/propose",
            {"solutionId": str(sol.uuid), "budget": "10"},
            format="json",
        )
        assert r.status_code == 400


# ── engines ─────────────────────────────────────────────────────────────────────────────────
@pytest.mark.django_db
def test_spec11_engines_registered_and_close_due_requests():
    from apps.buying.models import SolutionEstimateRequest
    from apps.engine import registry, runner

    names = {s.name: s for s in registry.all_engines()}
    assert names["buying.close_estimates"].queue == "default"
    assert names["discovery.purge_anonymous"].queue == "bulk"
    req = SolutionEstimateRequest.objects.create(
        solution=_solution(), client=UserFactory(), deadline=timezone.now() - timedelta(hours=1)
    )
    run = runner.execute("buying.close_estimates", {"run_key": "t1"})
    assert run.output_ref == {"closed": 1}
    req.refresh_from_db()
    assert req.status == "not_enough"


# ── quick services (task 3) ─────────────────────────────────────────────────────────────────
@pytest.mark.django_db
def test_quick_services_filter_and_fastest_delivery():
    from rest_framework.test import APIClient

    from apps.marketplace.models import Service, ServicePackage

    prov = _provider("qs")
    for slug, days in (("fast", 1), ("two", 2), ("slow", 7)):
        svc = Service.objects.create(provider=prov, slug=slug, title=slug, status="published")
        ServicePackage.objects.create(
            service=svc, tier="basic", name="B", price_amount=10, delivery_days=days
        )
        ServicePackage.objects.create(
            service=svc, tier="premium", name="P", price_amount=20, delivery_days=days + 5
        )
    Service.objects.create(provider=prov, slug="nopkg", title="nopkg", status="published")
    url = f"{API}/discovery/search"

    def titles(**extra):
        r = APIClient().post(url, {"mode": "services", **extra}, format="json")
        assert r.status_code == 200
        return {i["title"]: i["service"]["fastestDeliveryDays"] for i in r.json()["data"]["items"]}

    assert titles() == {"fast": 1, "two": 2, "slow": 7, "nopkg": None}
    assert titles(maxDeliveryDays=1) == {"fast": 1}
    assert titles(maxDeliveryDays=2) == {"fast": 1, "two": 2}
    bad = APIClient().post(url, {"mode": "services", "maxDeliveryDays": 0}, format="json")
    assert bad.status_code == 400


@pytest.mark.django_db
def test_expert_profile_lists_only_free_future_slots(expert):
    from rest_framework.test import APIClient

    ex, ctype, slot = expert
    past = ConsultationSlot.objects.create(
        expert=ex, start=timezone.now() - timedelta(days=1), end=timezone.now()
    )
    from apps.buying.services import availability_for

    ids = [s["id"] for d in availability_for(ex) for s in d["slots"]]
    assert ids == [str(slot.uuid)] and str(past.uuid) not in ids
    auth(UserFactory()).post(
        f"{API}/consultations/bookings",
        {"slotId": str(slot.uuid), "consultationTypeId": str(ctype.uuid)},
        format="json",
    )
    assert availability_for(ex) == []
    ConsultationSlot.objects.create(
        expert=ex, start=slot.start + timedelta(hours=2), end=slot.start + timedelta(hours=3)
    )
    r = APIClient().get(f"{API}/offerings/expert/{ex.uuid}")
    assert r.status_code == 200
    assert len(r.json()["data"]["availability"][0]["slots"]) == 1
