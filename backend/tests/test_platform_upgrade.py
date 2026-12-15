"""Spec 02 gap tests: supported versions, deploy check, image settings, /health/ sha."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import warnings
from importlib import metadata
from pathlib import Path

import django
import pytest
from django.core.management import call_command

BACKEND = Path(__file__).resolve().parents[1]
REPO = BACKEND.parent


def _pins(filename: str) -> dict[str, str]:
    pins = {}
    for line in (BACKEND / "requirements" / filename).read_text().splitlines():
        m = re.match(r"^([A-Za-z0-9_.\-]+)(?:\[[^\]]+\])?==([^\s#]+)", line)
        if m:
            pins[m.group(1)] = m.group(2)
    return pins


# ── Task 1.1 / 1.2: versions ────────────────────────────────────────────────────
def test_django_is_the_5_2_lts_line():
    assert django.VERSION[:2] == (5, 2)
    assert _pins("base.txt")["Django"] == django.get_version()


def test_drf_supports_django_5_2():
    import rest_framework

    major, minor = (int(x) for x in rest_framework.VERSION.split(".")[:2])
    assert (major, minor) >= (3, 16)  # 3.16 is the first DRF with Django 5.2 support
    assert _pins("base.txt")["djangorestframework"] == rest_framework.VERSION


@pytest.mark.parametrize(
    "package",
    [
        "djangorestframework-simplejwt",
        "django-allauth",
        "drf-spectacular",
        "django-filter",
        "django-cors-headers",
        "django-unfold",
    ],
)
def test_upgraded_packages_run_at_the_pinned_version(package):
    pins = _pins("base.txt") | _pins("development.txt") | _pins("production.txt")
    if package not in pins:  # unfold may be pinned in another file
        pins = pins | _pins("test.txt")
    assert package in pins, f"{package} is not pinned in requirements/*.txt"
    assert metadata.version(package) == pins[package]


def test_system_check_raises_no_django_deprecation_warning():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        call_command("check")
    removed = [str(w.message) for w in caught if "RemovedInDjango" in w.category.__name__]
    assert removed == []


# ── Task 1.3: check --deploy with production settings ───────────────────────────
def test_check_deploy_with_production_settings_has_no_errors_and_no_security_warnings():
    pytest.importorskip("sentry_sdk")  # production-only dependency
    env = {
        **os.environ,
        "SECRET_KEY": "dummy-check-key-0123456789-abcdefghijklmnopqrstuvwxyz-ABCDEFGHIJ",
    }
    env.pop("DATABASE_URL", None)
    result = subprocess.run(  # noqa: S603  # nosec B603 - fixed argv, no shell
        [
            sys.executable,
            "manage.py",
            "check",
            "--deploy",
            "--fail-level",
            "ERROR",
            "--settings=config.settings.production",
        ],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
    )
    output = result.stdout + result.stderr
    assert result.returncode == 0, output[-2000:]
    assert "security.W" not in output


def test_ci_runs_the_deploy_check():
    workflow = (REPO / ".github" / "workflows" / "backend-ci.yml").read_text()
    assert "check --deploy" in workflow and "config.settings.production" in workflow


# ── Task 5: image settings and the sha in /health/ ──────────────────────────────
def test_backend_image_is_python_3_12_non_root_with_healthcheck():
    text = (BACKEND / "Dockerfile").read_text()
    assert re.search(r"^FROM python:3\.12-slim@sha256:[0-9a-f]{64} ", text, re.M)  # pinned
    assert re.search(r"^USER appuser$", text, re.M)
    assert re.search(r"^HEALTHCHECK ", text, re.M)


def test_health_endpoints_report_the_deployed_sha(api_client, settings, db):
    settings.GIT_SHA = "abc1234def"
    live = api_client.get("/api/v1/health/live/").json()
    ready = api_client.get("/api/v1/health/ready/").json()
    assert live["data"]["sha"] == "abc1234def"
    assert ready["data"]["sha"] == "abc1234def"


def test_compose_passes_git_sha_to_the_backend():
    assert "GIT_SHA" in (REPO / "docker-compose.yml").read_text()
