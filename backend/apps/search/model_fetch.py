"""
Download the embedding model to a folder (Spec 04 task 5: "model download at image build").

Plain Python on purpose, no Django import: the Dockerfile can call it at build time, and
`manage.py fetch_embedding_model` is a thin wrapper. It refuses to start when the disk is too
small, because the weights are about 470 MB and the torch wheel needs more room on top.

Nothing here runs by default: the Dockerfile step is behind `PRELOAD_EMBEDDING_MODEL=true` and the
search flags stay off until the model is on disk (see docs/search-embeddings.md).
"""

from __future__ import annotations

import os
import shutil

MODEL = "intfloat/multilingual-e5-small"
MIN_FREE_GB = 4.0


class FetchRefused(RuntimeError):
    pass


def free_gb(path: str) -> float:
    probe = path
    while probe and not os.path.exists(probe):
        probe = os.path.dirname(probe)
    return shutil.disk_usage(probe or ".").free / 1024**3


def fetch(path: str, name: str = MODEL, min_free_gb: float = MIN_FREE_GB) -> str:
    """Download `name` into `path` and return the path. Raises FetchRefused with the reason."""
    if not path:
        raise FetchRefused("no target folder: pass --path or set SEARCH_EMBEDDING_MODEL_PATH")
    free = free_gb(path)
    if free < min_free_gb:
        raise FetchRefused(
            f"only {free:.1f} GB free, need {min_free_gb:.1f} GB: nothing downloaded"
        )
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise FetchRefused(
            "sentence-transformers is not installed (requirements/embeddings.txt)"
        ) from exc
    SentenceTransformer(name).save(path)
    return path


if __name__ == "__main__":  # python -m apps.search.model_fetch /opt/models/e5-small
    import sys

    try:
        print(
            fetch(
                sys.argv[1]
                if len(sys.argv) > 1
                else os.environ.get("SEARCH_EMBEDDING_MODEL_PATH", "")
            )
        )
    except FetchRefused as err:
        raise SystemExit(f"refused: {err}")
