"""Tenant isolation + pagination envelope on list endpoints."""

import pytest

from tests.factories import MembershipFactory, OrganizationFactory, OrgRoleFactory, UserFactory

pytestmark = [pytest.mark.integration, pytest.mark.security]


def _auth(client_factory, user):
    from rest_framework.test import APIClient
    from rest_framework_simplejwt.tokens import RefreshToken

    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def test_pagination_envelope_shape(auth_client):
    resp = auth_client.get("/api/v1/organizations")
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    data = body["data"]
    # Frontend Paginated<T> contract
    assert set(data.keys()) == {"count", "next", "previous", "results"}
    assert isinstance(data["results"], list)


def test_tenant_isolation_memberships(db):
    """User A must only see their own memberships, never User B's org."""
    org_a = OrganizationFactory()
    role_a = OrgRoleFactory(organization=org_a)
    MembershipFactory(user=org_a.owner, organization=org_a, role=role_a)

    org_b = OrganizationFactory()
    role_b = OrgRoleFactory(organization=org_b)
    user_b = UserFactory()
    MembershipFactory(user=user_b, organization=org_b, role=role_b)

    client_a = _auth(None, org_a.owner)
    resp = client_a.get("/api/v1/memberships")
    results = resp.json()["data"]["results"]
    org_names = {m["organization"]["name"] for m in results}
    assert org_a.name in org_names
    assert org_b.name not in org_names  # no cross-tenant leak
