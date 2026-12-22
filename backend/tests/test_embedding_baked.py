"""The embedding model is baked into the image at build time and loaded offline at run time.

No docker build runs here: these tests read the Dockerfile text and exercise the encoder with a
stand-in SentenceTransformer, so they prove the wiring, not that an image builds.
"""

import re
import sys
from pathlib import Path

import pytest

from tests.test_search_engine import _clean_cache, build_index, corpus, search  # noqa: F401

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

    monkeypatch.setitem(
        sys.modules, "sentence_transformers", type("M", (), {"SentenceTransformer": Fake})
    )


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


# ── PRELOAD_EMBEDDING_MODEL=false: the slim image still answers with keyword results ─────────
# That image has no sentence-transformers (requirements/embeddings.txt is not installed) and no
# model folder, while SEARCH_EMBEDDING_MODEL_PATH still points at /opt/models/e5-small.
@pytest.mark.django_db
@pytest.mark.parametrize("missing", ["library", "folder"])
def test_slim_image_semantic_search_falls_back_to_keyword_results(
    missing, monkeypatch, settings, tmp_path, corpus  # noqa: F811
):
    from apps.search import embeddings

    settings.SEARCH_EMBEDDINGS_ENABLED = True
    settings.SEARCH_EMBEDDING_ENCODER = "apps.search.embeddings.SentenceTransformerEncoder"
    settings.SEARCH_EMBEDDING_MODEL_PATH = str(tmp_path / "e5-small")  # never created
    settings.SEARCH_USE_INDEX = True
    if missing == "library":
        monkeypatch.setitem(sys.modules, "sentence_transformers", None)  # import fails
    else:
        _fake_st(monkeypatch, [])
    embeddings._load.cache_clear()
    build_index()

    assert embeddings.get_encoder() is None
    assert embeddings.health()["state"] == "no_encoder"
    data = search({"mode": "talent", "query": "react", "semantic": True}).json()["data"]
    assert data["mode_fallback"] is True
    assert [i["title"] for i in data["items"]] == ["Ali Hassan"]  # keyword results still shown
