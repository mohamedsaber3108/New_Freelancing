"""admin.access is not a wildcard for legal operator permissions; staff + explicit perm required."""

from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace

import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import Role
from apps.finance.models import RefundCase
from apps.legal.models import PrivacyRequest
from apps.legal.permissions import IsFinancePolicyAdmin, IsLegalPolicyAdmin, IsPrivacyAdmin
from apps.marketplace.moderation import CanModerate
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db

OPERATOR_GET = "/api/v1/legal/operator/privacy-requests"
FINANCE_GET = "/api/v1/chargebacks"


def _client(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def _nonstaff_admin():
    # platform_admin role holds admin.access plus every explicit permission, but is not staff.
    return UserFactory(email="nsadmin@usam.test", role=Role.PLATFORM_ADMIN, is_staff=False)


def _staff_admin():
    return UserFactory(email="sadmin@usam.test", role=Role.PLATFORM_ADMIN, is_staff=True)


def _staff_without_perm():
    return UserFactory(email="sclient@usam.test", role=Role.INDIVIDUAL_CLIENT, is_staff=True)


@pytest.mark.parametrize("url", [OPERATOR_GET, FINANCE_GET])
def test_non_staff_with_admin_access_is_forbidden(url):
    assert _client(_nonstaff_admin()).get(url).status_code == 403


@pytest.mark.parametrize("url", [OPERATOR_GET, FINANCE_GET])
def test_staff_without_explicit_permission_is_forbidden(url):
    assert _client(_staff_without_perm()).get(url).status_code == 403


@pytest.mark.parametrize("url", [OPERATOR_GET, FINANCE_GET])
def test_staff_with_explicit_permission_is_allowed(url):
    assert _client(_staff_admin()).get(url).status_code == 200


@pytest.mark.parametrize("cls", [IsLegalPolicyAdmin, IsPrivacyAdmin, IsFinancePolicyAdmin])
def test_permission_classes_enforce_staff_and_permission(cls):
    def req(user):
        return SimpleNamespace(user=user)

    assert cls().has_permission(req(_nonstaff_admin()), None) is False
    assert cls().has_permission(req(_staff_without_perm()), None) is False
    assert cls().has_permission(req(_staff_admin()), None) is True


MODERATION_GET = "/api/v1/staff/moderation/services"


def _inactive_staff_admin():
    return UserFactory(
        email="idadmin@usam.test", role=Role.PLATFORM_ADMIN, is_staff=True, is_active=False
    )


def test_moderation_requires_active_staff_and_permission():
    assert _client(_nonstaff_admin()).get(MODERATION_GET).status_code == 403
    assert _client(_staff_without_perm()).get(MODERATION_GET).status_code == 403
    assert _client(_staff_admin()).get(MODERATION_GET).status_code == 200


@pytest.mark.parametrize(
    "cls", [IsLegalPolicyAdmin, IsPrivacyAdmin, IsFinancePolicyAdmin, CanModerate]
)
def test_inactive_staff_with_permission_is_refused(cls):
    req = SimpleNamespace(user=_inactive_staff_admin())
    assert cls().has_permission(req, None) is False


def test_can_moderate_class_enforces_staff():
    assert CanModerate().has_permission(SimpleNamespace(user=_nonstaff_admin()), None) is False
    assert CanModerate().has_permission(SimpleNamespace(user=_staff_admin()), None) is True


def test_finance_governance_endpoints_gate_and_step_up_still_required():
    rid = "/api/v1/refunds/00000000-0000-0000-0000-000000000001"
    nonstaff = _client(_nonstaff_admin())
    assert nonstaff.post(f"{rid}/approve", {}, format="json").status_code == 403
    assert nonstaff.post(f"{rid}/reject", {}, format="json").status_code == 403
    # Staff with finance.manage passes the role gate (unknown id -> 404, not 403).
    staff = _client(_staff_admin())
    assert staff.post(f"{rid}/approve", {}, format="json").status_code == 404
    # execute also needs step-up: staff without a proof is refused.
    assert staff.post(f"{rid}/execute", {}, format="json").status_code in (401, 403)


def test_refund_detail_non_owner_non_staff_forbidden_via_alias():
    owner = UserFactory(email="rowner@usam.test", role=Role.INDIVIDUAL_CLIENT)
    case = RefundCase.objects.create(user=owner, amount_requested=Decimal("10"))
    url = f"/api/v1/refunds/{case.uuid}"
    assert _client(_nonstaff_admin()).get(url).status_code == 403
    assert _client(owner).get(url).status_code == 200
    assert _client(_staff_admin()).get(url).status_code == 200


def test_normal_user_can_still_file_own_privacy_request():
    user = UserFactory(email="own@usam.test", role=Role.INDIVIDUAL_CLIENT)
    client = _client(user)
    resp = client.post("/api/v1/privacy/requests", {"requestType": "access"}, format="json")
    assert resp.status_code in (200, 201), resp.content
    assert PrivacyRequest.objects.filter(user=user).count() == 1
    assert client.get("/api/v1/privacy/requests").status_code == 200
