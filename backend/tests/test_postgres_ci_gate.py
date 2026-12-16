"""Spec 04 task 6: the PostgreSQL-only search tests must run in CI, not be skipped."""

import importlib
import sys
from pathlib import Path

import pytest
from django.core.exceptions import ImproperlyConfigured

REPO = Path(__file__).resolve().parents[2]
CI = REPO / ".github" / "workflows" / "backend-ci.yml"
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


def test_the_ci_workflow_runs_both_postgres_tests_with_the_postgres_settings():
    text = CI.read_text(encoding="utf-8")
    assert "--ds=config.settings.postgres_test" in text
    for test_id in POSTGRES_TESTS:
        assert test_id in text, f"{test_id} is not run by the PostgreSQL step"
        path, name = test_id.split("::")
        assert f"def {name}(" in (REPO / "backend" / path).read_text(encoding="utf-8")
    assert "image: postgres:" in text or "image: pgvector/pgvector:" in text
    assert "DATABASE_URL: postgres://" in text
