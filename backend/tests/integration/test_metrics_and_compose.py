"""Spec 13 tasks 4, 7, 10: /metrics guard, compose profiles, config files, load scripts."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from django.core.management import call_command

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[3]
BACKEND = ROOT / "backend"


# ── /metrics guard ───────────────────────────────────────────────────────────
def test_metrics_is_404_when_disabled(client, settings):
    settings.METRICS_ENABLED = False
    assert client.get("/metrics").status_code == 404


def test_metrics_served_to_internal_caller(client, settings, db):
    settings.METRICS_ENABLED = True
    settings.METRICS_TOKEN = ""
    resp = client.get("/metrics", REMOTE_ADDR="172.18.0.5")
    assert resp.status_code == 200
    assert b"usam_celery_queue_depth" in resp.content or b"python_info" in resp.content


def test_metrics_refuses_forwarded_requests(client, settings):
    settings.METRICS_ENABLED = True
    resp = client.get("/metrics", REMOTE_ADDR="172.18.0.5", HTTP_X_FORWARDED_FOR="8.8.8.8")
    assert resp.status_code == 403


def test_metrics_refuses_public_address(client, settings):
    settings.METRICS_ENABLED = True
    assert client.get("/metrics", REMOTE_ADDR="8.8.8.8").status_code == 403


def test_metrics_token_required_when_set(client, settings, db):
    settings.METRICS_ENABLED = True
    settings.METRICS_TOKEN = "s3cret"
    assert client.get("/metrics", REMOTE_ADDR="10.0.0.2").status_code == 403
    ok = client.get("/metrics", REMOTE_ADDR="10.0.0.2", HTTP_AUTHORIZATION="Bearer s3cret")
    assert ok.status_code == 200


def _settings_probe(code, **env):
    full = {**os.environ, "DJANGO_SETTINGS_MODULE": "config.settings.test", **env}
    return subprocess.run(
        [sys.executable, "-c", code], cwd=BACKEND, env=full, capture_output=True, text=True
    )


def test_prometheus_middleware_only_loaded_when_enabled():
    code = (
        "from django.conf import settings as s;print(any('prometheus' in m for m in s.MIDDLEWARE))"
    )
    assert _settings_probe(code, METRICS_ENABLED="false").stdout.strip() == "False"
    assert _settings_probe(code, METRICS_ENABLED="true").stdout.strip() == "True"


def test_pgbouncer_flag_disables_server_side_cursors():
    code = (
        "from django.conf import settings as s;"
        "print(s.DATABASES['default'].get('DISABLE_SERVER_SIDE_CURSORS', False))"
    )
    base = {"DJANGO_SETTINGS_MODULE": "config.settings.base"}  # test settings replace DATABASES
    assert _settings_probe(code, DB_USE_PGBOUNCER="true", **base).stdout.strip() == "True"
    assert _settings_probe(code, **base).stdout.strip() == "False"


# ── compose profiles ─────────────────────────────────────────────────────────
def _compose():
    return yaml.safe_load((ROOT / "docker-compose.yml").read_text())["services"]


def test_optional_services_sit_behind_profiles():
    services = _compose()
    observability = [
        "prometheus",
        "node-exporter",
        "postgres-exporter",
        "redis-exporter",
        "grafana",
    ]
    for name in observability:
        assert services[name]["profiles"] == ["observability"], name
    assert services["pgbouncer"]["profiles"] == ["pooling"]


def test_existing_services_have_no_profile():
    services = _compose()
    for name in ("db", "redis", "web", "asgi", "beat", "frontend", "nginx"):
        assert "profiles" not in services[name], name


def test_grafana_is_loopback_only_and_needs_a_password():
    grafana = _compose()["grafana"]
    assert all(p.startswith("127.0.0.1:") for p in grafana["ports"])
    assert "GRAFANA_ADMIN_PASSWORD" in grafana["environment"]["GF_SECURITY_ADMIN_PASSWORD"]
    assert "exit 1" in " ".join(grafana["entrypoint"])
    assert "ports" not in _compose()["prometheus"]


def test_compose_mounts_exist_and_images_are_pinned():
    for name, svc in _compose().items():
        if "profiles" not in svc:
            continue
        assert ":" in svc["image"] and not svc["image"].endswith(":latest"), name
        for vol in svc.get("volumes", []):
            host = vol.split(":")[0]
            if host.startswith("./"):
                assert (ROOT / host).exists(), f"{name}: {host}"


def test_observability_config_files_are_valid():
    base = ROOT / "deploy" / "observability"
    prom = yaml.safe_load((base / "prometheus.yml").read_text())
    assert {j["job_name"] for j in prom["scrape_configs"]} >= {
        "django",
        "node",
        "postgres",
        "redis",
    }
    rules = yaml.safe_load((base / "alerts.yml").read_text())["groups"][0]["rules"]
    assert {"InstanceDown", "High5xxRate", "SlowRequestsP95", "DiskAlmostFull"} <= {
        r["alert"] for r in rules
    }
    grafana_rules = yaml.safe_load((base / "grafana/provisioning/alerting/rules.yml").read_text())
    assert grafana_rules["groups"][0]["rules"]
    import json

    dash = json.loads((base / "grafana/dashboards/usam-overview.json").read_text())
    assert len(dash["panels"]) >= 8
    yaml.safe_load((base / "db-tuning.override.yml").read_text())


# ── slow-query report ────────────────────────────────────────────────────────
def test_slow_query_report_is_none_on_sqlite(db):
    from apps.core.pgstats import slow_query_report

    assert slow_query_report() is None


def test_pg_slow_report_command_on_sqlite(db):
    from io import StringIO

    out = StringIO()
    call_command("pg_slow_report", stdout=out)
    assert "not available" in out.getvalue()


def test_weekly_slow_query_task_skips_without_extension(db):
    from apps.core.tasks import weekly_slow_query_report

    assert weekly_slow_query_report() == 0


def test_weekly_report_is_seeded(db):
    from django_celery_beat.models import PeriodicTask

    assert PeriodicTask.objects.filter(name="usam-weekly-slow-query-report").exists()


# ── load scripts ─────────────────────────────────────────────────────────────
def test_k6_scripts_guard_the_target_and_share_thresholds():
    load = ROOT / "deploy" / "load"
    common = (load / "common.js").read_text()
    assert "staging" in common and "Refusing" in common
    assert "p(95)<800" in common
    for name in ("catalog.js", "search.js", "auth.js", "flows.js", "register.js"):
        text = (load / name).read_text()
        assert "baseUrl()" in text, name
    flows = (load / "flows.js").read_text()
    for needle in ("proposals", "engagement/fund", "platform/thread"):
        assert needle in flows
    search = (load / "search.js").read_text()
    assert "/api/v1/search?" in search and "/api/v1/discovery/search" in search
    assert "baseUrl" in (ROOT / "loadtest" / "ws500.js").read_text()


def test_staging_throttle_override_only_raises_env_named_rates():
    override_file = ROOT / "deploy" / "load" / "staging-throttles.override.yml"
    override = yaml.safe_load(override_file.read_text())
    assert set(override["services"]) == {"web", "asgi"}
    names = set(override["services"]["web"]["environment"])
    base = (ROOT / "backend" / "config" / "settings" / "base.py").read_text()
    for name in names:  # each name must be read by the settings, or the override does nothing
        assert f'config("{name}"' in base, name
    # defaults unchanged when the env names are not set (test settings replace the rates, so
    # read the production defaults from base.py itself)
    for name in ("THROTTLE_SEARCH", "THROTTLE_THREAD_POST", "THROTTLE_PROPOSAL_WRITE"):
        assert f'config("{name}", default="30/min")' in base, name


def test_register_scenario_stays_under_the_throttle_and_the_release_runs_it_on_staging():
    register = (ROOT / "deploy" / "load" / "register.js").read_text()
    assert "/api/v1/auth/register" in register and "acceptTerms: true" in register
    assert "sleep(13)" in register  # 4.6 a minute, under THROTTLE_AUTH_REGISTER 5/min
    deploy = (ROOT / "DEPLOY.md").read_text()
    step = deploy[deploy.index("## Step 3b") : deploy.index("## Step 4.")]
    assert "STAGING" in step and "register" in step and "deploy/load" in step
    assert "Do not run them against production" in step
    assert deploy.index("## Step 3b") < deploy.index("## Step 4.")  # before the deploy itself
