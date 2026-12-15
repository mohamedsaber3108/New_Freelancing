"""Test settings on a real PostgreSQL (DATABASE_URL), for the tests that need it.

The normal test settings use in-memory SQLite, so the PostgreSQL-only tests (pg_trgm and tsvector
search, jsonb facet counts) are skipped there. CI runs them with these settings against its
PostgreSQL service: `pytest --ds=config.settings.test_postgres <test ids>` (see
.github/workflows/backend-ci.yml). Without a PostgreSQL DATABASE_URL this module refuses to load,
so a run can never fall back to SQLite and skip those tests without anyone noticing.
"""

from decouple import config
from django.core.exceptions import ImproperlyConfigured

from .test import *  # noqa: F401,F403

_url = config("DATABASE_URL", default="")
if not _url.startswith(("postgres://", "postgresql://")):
    raise ImproperlyConfigured("config.settings.test_postgres needs DATABASE_URL to be PostgreSQL")

import dj_database_url  # noqa: E402

DATABASES = {"default": dj_database_url.parse(_url)}
