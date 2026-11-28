"""admin.access is not a wildcard for legal operator permissions; staff + explicit perm required."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import Role
from apps.legal.models import PrivacyRequest
from apps.legal.permissions import IsFinancePolicyAdmin, IsLegalPolicyAdmin, IsPrivacyAdmin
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


def test_normal_user_can_still_file_own_privacy_request():
    user = UserFactory(email="own@usam.test", role=Role.INDIVIDUAL_CLIENT)
    client = _client(user)
    resp = client.post("/api/v1/privacy/requests", {"requestType": "access"}, format="json")
    assert resp.status_code in (200, 201), resp.content
    assert PrivacyRequest.objects.filter(user=user).count() == 1
    assert client.get("/api/v1/privacy/requests").status_code == 200
