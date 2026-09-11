"""Auth flow: register, login, refresh, /users/me, change password — frontend contract."""
import pytest

from apps.accounts.models import User

pytestmark = pytest.mark.integration


def _register_payload(email="new@usam.test"):
    return {
        "intent": "freelance",
        "firstName": "Nada",
        "lastName": "Ali",
        "email": email,
        "password": "strongpass123",
        "country": "EG",
        "language": "en",
        "acceptTerms": True,
    }


def test_register_returns_session_shape(api_client, db):
    resp = api_client.post("/api/v1/auth/register", _register_payload(), format="json")
    assert resp.status_code == 201
    body = resp.json()
    assert body["success"] is True
    data = body["data"]
    # Session contract
    assert set(data.keys()) >= {"user", "accessToken", "refreshToken", "onboardingComplete",
                                "emailVerified"}
    # User contract
    user = data["user"]
    assert set(user.keys()) == {"id", "name", "nameAr", "email", "avatarUrl", "role",
                                "permissions", "locale", "organizationId"}
    assert user["role"] == "freelancer"
    assert isinstance(user["permissions"], list)


def test_register_duplicate_email_returns_field_error(api_client, db):
    api_client.post("/api/v1/auth/register", _register_payload("dup@usam.test"), format="json")
    resp = api_client.post("/api/v1/auth/register", _register_payload("dup@usam.test"),
                           format="json")
    assert resp.status_code == 400
    body = resp.json()
    assert body["success"] is False
    assert body["code"] == "VALIDATION_ERROR"
    assert "email" in body["errors"]


def test_login_and_me(api_client, db):
    api_client.post("/api/v1/auth/register", _register_payload("login@usam.test"), format="json")
    resp = api_client.post("/api/v1/auth/login",
                           {"email": "login@usam.test", "password": "strongpass123"}, format="json")
    assert resp.status_code == 200
    token = resp.json()["data"]["accessToken"]

    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    me = api_client.get("/api/v1/users/me")
    assert me.status_code == 200
    assert me.json()["data"]["email"] == "login@usam.test"


def test_login_invalid_credentials(api_client, db):
    resp = api_client.post("/api/v1/auth/login",
                           {"email": "nobody@usam.test", "password": "x"}, format="json")
    assert resp.status_code == 400
    assert resp.json()["success"] is False


def test_me_requires_auth(api_client, db):
    resp = api_client.get("/api/v1/users/me")
    assert resp.status_code == 401
    body = resp.json()
    assert body["success"] is False
    assert body["code"] == "AUTHENTICATION_REQUIRED"


def test_token_refresh_rotates(api_client, db):
    reg = api_client.post("/api/v1/auth/register", _register_payload("ref@usam.test"),
                          format="json").json()["data"]
    resp = api_client.post("/api/v1/auth/refresh", {"refreshToken": reg["refreshToken"]},
                           format="json")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["accessToken"]
    assert data["refreshToken"] != reg["refreshToken"]  # rotation


def test_change_password(auth_client, user):
    resp = auth_client.post("/api/v1/users/me/change-password",
                            {"currentPassword": "testpass12345", "password": "newpass45678"},
                            format="json")
    assert resp.status_code == 200
    user.refresh_from_db()
    assert user.check_password("newpass45678")


def test_soft_delete_account(auth_client, user):
    resp = auth_client.delete("/api/v1/users/me")
    assert resp.status_code == 204
    user.refresh_from_db()
    assert user.is_deleted is True
    assert user.deleted_at is not None
    assert User.objects.filter(pk=user.pk).exists()  # not hard-deleted
