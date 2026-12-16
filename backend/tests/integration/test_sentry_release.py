"""Spec 13 task 6: the backend reports to Sentry with release = git SHA, and the frontend image is
built with the same SHA."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[3]
BACKEND = ROOT / "backend"

# Import the production settings with sentry_sdk.init replaced by a recorder.
PROBE = (
    "import json, sentry_sdk\n"
    "calls = []\n"
    "sentry_sdk.init = lambda **kw: calls.append(kw)\n"
    "import config.settings.production\n"
    "print(json.dumps(calls))\n"
)


def _probe(**env):
    full = {
        **{k: v for k, v in os.environ.items() if k not in ("SENTRY_DSN", "GIT_SHA")},
        "DJANGO_SETTINGS_MODULE": "config.settings.production",
        "SECRET_KEY": "x" * 50,
        "ALLOWED_HOSTS": "example.test",
        **env,
    }
    out = subprocess.run(
        [sys.executable, "-c", PROBE], cwd=BACKEND, env=full, capture_output=True, text=True
    )
    assert out.returncode == 0, out.stderr[-800:]
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_sentry_starts_with_the_git_sha_as_release_and_no_personal_data():
    calls = _probe(SENTRY_DSN="https://key@o1.ingest.example.invalid/1", GIT_SHA="abc1234def")
    assert len(calls) == 1
    assert calls[0]["release"] == "abc1234def"
    assert calls[0]["send_default_pii"] is False
    assert calls[0]["dsn"].startswith("https://key@")


def test_sentry_is_not_started_without_a_dsn():
    assert _probe(GIT_SHA="abc1234def") == []


def test_release_is_none_when_the_build_has_no_sha():
    calls = _probe(SENTRY_DSN="https://key@o1.ingest.example.invalid/1")
    assert calls[0]["release"] is None


def test_the_frontend_image_is_built_with_the_git_sha():
    compose = yaml.safe_load((ROOT / "docker-compose.yml").read_text())["services"]["frontend"]
    assert compose["build"]["args"]["VITE_GIT_SHA"] == "${GIT_SHA:-unknown}"
    dockerfile = (ROOT / "Dockerfile.frontend").read_text()
    arg, env = dockerfile.index("ARG VITE_GIT_SHA"), dockerfile.index("ENV VITE_GIT_SHA")
    # both come before the build, or the bundle would not see the value
    assert arg < env < dockerfile.index("RUN npm run build")
    assert re.search(r"ENV VITE_GIT_SHA=\$\{VITE_GIT_SHA\}", dockerfile)
