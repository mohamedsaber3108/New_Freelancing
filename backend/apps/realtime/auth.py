"""JWT check for the first WebSocket message. The token never appears in the URL."""

from __future__ import annotations

from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed, InvalidToken, TokenError


def authenticate_token(raw: str):
    """Return `(user, exp_timestamp)` for a valid access token, or `(None, 0)`."""
    if not isinstance(raw, str) or not raw or len(raw) > 4096:
        return None, 0
    auth = JWTAuthentication()
    try:
        validated = auth.get_validated_token(raw)
        user = auth.get_user(validated)
    except (InvalidToken, TokenError, AuthenticationFailed):
        return None, 0
    return user, int(validated.get("exp", 0))
