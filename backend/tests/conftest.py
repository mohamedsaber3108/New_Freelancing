"""Shared pytest fixtures."""

import pytest
from rest_framework.test import APIClient

from tests.factories import UserFactory


@pytest.fixture(autouse=True)
def _clear_runtime_config_cache():
    """Runtime config is cached for 30 s; the database rolls back between tests, the cache does
    not, so a value saved in one test must not leak into the next."""
    from django.core.cache import cache

    cache.delete_many(
        [f"runtime-config:{k}" for k in ("ai.budgets_usd", "ranking.exploration_share")]
    )
    yield


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user(db):
    return UserFactory()


@pytest.fixture
def auth_client(db, user):
    """APIClient authenticated as `user` via JWT (exercises the real auth path)."""
    from rest_framework_simplejwt.tokens import RefreshToken

    client = APIClient()
    access = str(RefreshToken.for_user(user).access_token)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    return client
