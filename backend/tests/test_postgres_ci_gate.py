"""CI must run the WHOLE backend suite on real PostgreSQL, on the production image and without
pgvector. SQLite hides column lengths, row locks and jsonb behaviour: a run that only names a few
tests on PostgreSQL let 37 production errors through (Dec 2026)."""

import importlib
import sys
from pathlib import Path

import pytest
from django.core.exceptions import ImproperlyConfigured

REPO = Path(__file__).resolve().parents[2]
CI = REPO / ".github" / "workflows" / "backend-ci.yml"
# Tests that only mean something on PostgreSQL. They skip on SQLite, so they must exist.
POSTGRES_TESTS = (
    "tests/test_search_engine.py::test_postgres_hybrid_retrieval_end_to_end",
    "tests/test_search_gaps.py::test_postgres_facets_equal_the_python_counts",
    "tests/test_p0_gaps.py::test_eight_parallel_accept_requests_release_the_money_once",
    "tests/test_staffapi_users.py::test_parallel_decisions_one_200_one_409_one_audit_row",
    "tests/test_staffapi_users.py::test_parallel_suspends_one_200_one_409_one_audit_row",
)


@pytest.mark.parametrize("url", ["", "sqlite:///x.db"])
def test_postgres_test_settings_refuse_to_load_without_a_postgres_url(monkeypatch, url):
    monkeypatch.setenv("DATABASE_URL", url)
    sys.modules.pop("config.settings.postgres_test", None)
    with pytest.raises(ImproperlyConfigured):
        importlib.import_module("config.settings.postgres_test")


def test_postgres_test_settings_use_the_database_url(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgres://u:p@db.example:5432/n")
    sys.modules.pop("config.settings.postgres_test", None)
    mod = importlib.import_module("config.settings.postgres_test")
    db = mod.DATABASES["default"]
    assert "postgresql" in db["ENGINE"] and db["NAME"] == "n" and db["HOST"] == "db.example"
    sys.modules.pop("config.settings.postgres_test", None)


def _postgres_job(text: str) -> str:
    start = text.index("\n  test-postgres:")
    return text[start:]


def test_the_ci_runs_the_full_suite_on_postgres_with_and_without_pgvector():
    job = _postgres_job(CI.read_text(encoding="utf-8"))
    assert "image: pgvector/pgvector:pg16" in job, "the production image is not tested"
    assert "image: postgres:16-alpine" in job, "no job without the pgvector extension"
    assert "pytest -q" in job and "--ds=config.settings.postgres_test" in job
    # The run line must not name test files or ids: that would be a subset, not the full suite.
    run_lines = [ln for ln in job.splitlines() if "--ds=config.settings.postgres_test" in ln]
    assert run_lines, "no pytest run on PostgreSQL"
    for line in run_lines:
        assert "tests/" not in line and "::" not in line, f"a subset is run: {line.strip()}"
    assert "DATABASE_URL: postgres://" in job


def test_the_postgres_only_tests_still_exist():
    for test_id in POSTGRES_TESTS:
        path, name = test_id.split("::")
        assert f"def {name}(" in (REPO / "backend" / path).read_text(encoding="utf-8"), test_id
