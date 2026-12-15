"""Spec 13 task 5: a log collector under the `observability` profile with 14-day retention."""

import tomllib
from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[3]
OBS = ROOT / "deploy" / "observability"


def _services():
    return yaml.safe_load((ROOT / "docker-compose.yml").read_text())["services"]


def test_collector_and_store_start_only_with_the_observability_profile():
    services = _services()
    for name in ("vector", "loki"):
        assert services[name]["profiles"] == ["observability"], name
    assert "/var/run/docker.sock:/var/run/docker.sock:ro" in services["vector"]["volumes"]


def test_retention_is_a_setting_that_defaults_to_14_days():
    services = _services()
    assert services["loki"]["environment"]["LOG_RETENTION_DAYS"] == "${LOG_RETENTION_DAYS:-14}"
    assert "-config.expand-env=true" in services["loki"]["command"]
    cfg = yaml.safe_load((OBS / "loki.yml").read_text().replace("${LOG_RETENTION_DAYS:-14}", "14"))
    assert cfg["limits_config"]["retention_period"] == "14d"
    assert cfg["compactor"]["retention_enabled"] is True
    assert "${LOG_RETENTION_DAYS:-14}d" in (OBS / "loki.yml").read_text()


def test_vector_config_is_valid_toml_that_reads_app_logs_and_ships_to_loki():
    cfg = tomllib.loads((OBS / "vector.toml").read_text())
    labels = cfg["sources"]["app"]["include_labels"]
    for service in ("web", "asgi", "worker-default", "beat"):
        assert f"com.docker.compose.service={service}" in labels
    assert cfg["sinks"]["loki"]["endpoint"] == "http://loki:3100"
    assert cfg["sinks"]["loki"]["inputs"] == ["parse"] and cfg["transforms"]["parse"]["inputs"] == [
        "app"
    ]
    # every service the config names exists in the compose file
    names = _services().keys()
    assert all(label.rsplit("=", 1)[1] in names for label in labels)


def test_grafana_has_a_loki_datasource():
    ds = yaml.safe_load((OBS / "grafana/provisioning/datasources/loki.yml").read_text())
    assert ds["datasources"][0]["type"] == "loki"
    assert ds["datasources"][0]["url"] == "http://loki:3100"
