"""M1: org creation, invitations, members, workspace switch, tenant isolation on writes."""
import pytest

from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from tests.factories import UserFactory

pytestmark = [pytest.mark.integration, pytest.mark.security]


def _client_for(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def _biz_user():
    return UserFactory(role="business_owner")


def test_create_organization(db):
    owner = _biz_user()
    c = _client_for(owner)
    resp = c.post("/api/v1/organizations/create",
                  {"name": "Acme", "type": "company", "country": "EG"}, format="json")
    assert resp.status_code == 201
    org = resp.json()["data"]
    assert org["name"] == "Acme"
    # Owner now has a membership + the org appears in their list.
    mine = c.get("/api/v1/organizations").json()["data"]["results"]
    assert any(o["name"] == "Acme" for o in mine)


def test_invitation_and_accept_flow(db):
    owner = _biz_user()
    oc = _client_for(owner)
    org = oc.post("/api/v1/organizations/create", {"name": "Beta", "type": "company"},
                  format="json").json()["data"]
    # Invite a new member.
    invitee = UserFactory(email="invitee@usam.test")
    inv = oc.post(f"/api/v1/organizations/{org['id']}/invitations",
                  {"email": "invitee@usam.test", "role": "member"}, format="json")
    assert inv.status_code == 201
    token = inv.json()["data"]["token"]
    # Invitee accepts.
    ic = _client_for(invitee)
    acc = ic.post("/api/v1/invitations/accept", {"token": token}, format="json")
    assert acc.status_code == 200
    assert acc.json()["data"]["role"] == "member"
    # Invitee now sees the org.
    assert any(o["name"] == "Beta"
               for o in ic.get("/api/v1/organizations").json()["data"]["results"])


def test_members_list_requires_membership(db):
    owner = _biz_user()
    oc = _client_for(owner)
    org = oc.post("/api/v1/organizations/create", {"name": "Gamma"}, format="json").json()["data"]
    # A non-member cannot list members (tenant isolation).
    outsider = _client_for(UserFactory())
    resp = outsider.get(f"/api/v1/organizations/{org['id']}/members")
    assert resp.status_code == 403


def test_workspace_switch(db):
    owner = _biz_user()
    oc = _client_for(owner)
    org = oc.post("/api/v1/organizations/create", {"name": "Delta"}, format="json").json()["data"]
    ws = oc.post(f"/api/v1/organizations/{org['id']}/workspaces",
                 {"name": "Design"}, format="json")
    assert ws.status_code == 201
    ws_id = ws.json()["data"]["id"]
    switched = oc.post(f"/api/v1/workspaces/{ws_id}/switch", {}, format="json")
    assert switched.status_code == 200
    assert switched.json()["data"]["is_primary"] is True


def test_individual_client_cannot_create_org(db):
    # RBAC: individual_client lacks organization.create.
    client_user = UserFactory(role="individual_client")
    resp = _client_for(client_user).post("/api/v1/organizations/create",
                                         {"name": "Nope"}, format="json")
    assert resp.status_code == 403
