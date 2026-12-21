"""The embedding model is baked into the image at build time and loaded offline at run time.

No docker build runs here: these tests read the Dockerfile text and exercise the encoder with a
stand-in SentenceTransformer, so they prove the wiring, not that an image builds.
"""

import re
import sys
from pathlib import Path

import pytest

DOCKERFILE = (Path(__file__).resolve().parents[1] / "Dockerfile").read_text()


def test_dockerfile_downloads_the_model_at_build_time_by_default():
    assert "ARG PRELOAD_EMBEDDING_MODEL=true" in DOCKERFILE
    run = re.search(r"^RUN if \[ \"\$PRELOAD_EMBEDDING_MODEL\".*?fi$", DOCKERFILE, re.M | re.S)
    assert run, "no build-time model step"
    assert "requirements/embeddings.txt" in run.group(0)
    assert 'python -m apps.search.model_fetch "$SEARCH_EMBEDDING_MODEL_PATH"' in run.group(0)


def test_dockerfile_points_runtime_at_the_baked_path_and_forces_offline():
    assert "ARG SEARCH_EMBEDDING_MODEL_PATH=/opt/models/e5-small" in DOCKERFILE
    env = DOCKERFILE[DOCKERFILE.index("ENV SEARCH_EMBEDDING_MODEL_PATH=") :]
    env = env[: env.index("\n\n")]
    for needle in (
        "SEARCH_EMBEDDING_MODEL_PATH=${SEARCH_EMBEDDING_MODEL_PATH}",
        "HF_HOME=/opt/hf-cache",
        "HF_HUB_OFFLINE=${PRELOAD_EMBEDDING_MODEL}",
        "TRANSFORMERS_OFFLINE=${PRELOAD_EMBEDDING_MODEL}",
    ):
        assert needle in env
    # the model is fetched before the switch to the non-root user and stays readable by it
    assert DOCKERFILE.index("model_fetch") < DOCKERFILE.index("USER appuser")
    assert "chmod -R a+rX" in DOCKERFILE


def _fake_st(monkeypatch, calls):
    class Fake:
        def __init__(self, *args, **kwargs):
            calls.append((args, kwargs))

    monkeypatch.setitem(sys.modules, "sentence_transformers", type("M", (), {"SentenceTransformer": Fake}))


def test_encoder_loads_from_the_baked_folder_without_the_network(monkeypatch, settings, tmp_path):
    from apps.search.embeddings import SentenceTransformerEncoder

    calls = []
    _fake_st(monkeypatch, calls)
    settings.SEARCH_EMBEDDING_MODEL_PATH = str(tmp_path)
    SentenceTransformerEncoder()
    assert calls == [((str(tmp_path),), {"local_files_only": True})]


def test_encoder_fails_closed_when_the_baked_folder_is_missing(monkeypatch, settings, tmp_path):
    from apps.search.embeddings import EncoderUnavailable, SentenceTransformerEncoder

    calls = []
    _fake_st(monkeypatch, calls)
    settings.SEARCH_EMBEDDING_MODEL_PATH = str(tmp_path / "missing")
    with pytest.raises(EncoderUnavailable, match="folder not found"):
        SentenceTransformerEncoder()
    assert calls == []  # nothing tried to download

