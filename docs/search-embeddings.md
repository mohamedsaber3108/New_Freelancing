# Search embeddings: what ships, and the plan for the real model

Spec 04 task 5. Status: the engine, encoder interface, health check and build-time downloader are in the repo and tested. On 2026-12-16 the real model was downloaded and loaded on CPU with `torch==2.15.0+cpu`. The production image still has to be built with the preload flag.

## What is in the code now

- `backend/apps/search/embeddings.py`: encoder interface, flag handling, query embedding with a
  150 ms budget, a batch filler (`embed_pending`, 64 per batch) and `health()`.
- Flags, all off by default: `SEARCH_EMBEDDINGS_ENABLED`, `SEARCH_EMBEDDING_ENCODER` (dotted path
  to an encoder class). With either unset, `get_encoder()` returns `None`, vector search is
  skipped, and a request that asked for semantic mode gets `"mode_fallback": true` with keyword
  results. Search never fails because of the encoder.
- `HashingEncoder`: deterministic bag-of-words hashing, 384 dimensions. It is for tests and local
  runs. It is not a semantic model and must not be enabled in production.
- `SentenceTransformerEncoder`: the real model behind the same interface. It imports
  `sentence_transformers` only when constructed and raises `EncoderUnavailable` if the package is
  missing.
- Engine `search.embed_documents` (queue `bulk`) fills documents that have no embedding. A changed
  document loses its embedding at re-index, so the engine refills it.

## Health and the download helper

- `GET /api/v1/health/ready/` now carries `checks.embeddings`: `off` (flag off, no query run),
  `no_encoder` (flag on, no encoder loaded: search falls back to keywords), `partial` (some visible
  documents have no vector yet) or `ok`. It is information only; it never turns readiness into a 503.
- `python manage.py fetch_embedding_model --path <folder>` (or `python -m apps.search.model_fetch
  <folder>`) downloads the model. It refuses to start with less than 4 GB free and says so. The
  Dockerfile runs it at image build by default (`PRELOAD_EMBEDDING_MODEL=true`, installs
  `requirements/embeddings.txt` first; pass `--build-arg PRELOAD_EMBEDDING_MODEL=false` for a slim
  image). The image sets `SEARCH_EMBEDDING_MODEL_PATH=/opt/models/e5-small`, `HF_HOME` and
  `HF_HUB_OFFLINE`/`TRANSFORMERS_OFFLINE` (true when baked), and the encoder loads that folder with
  `local_files_only=True`, so a start never touches the network (tests/test_embedding_baked.py). Verified on 2026-12-16: the helper downloaded the
  466 MB model, and `SentenceTransformerEncoder` produced two 384-dimension vectors on CPU. The
  Docker image itself was not built (no Docker on this host).

## Real model plan (download path verified; production enablement pending)

The download and CPU inference path is verified. On 2026-12-16 the model folder was 466 MB and the
CPU-only virtualenv was 1.6 GB (the default PyPI CUDA torch install was 6.1 GB, so `embeddings.txt`
now pins `torch==2.15.0+cpu`). A build host still needs at least 4 GB free after dependencies and
2 GB RAM for the `bulk` worker. To enable it: build the image with `PRELOAD_EMBEDDING_MODEL=true`,
set `SEARCH_EMBEDDING_MODEL_PATH`, `SEARCH_EMBEDDINGS_ENABLED=true` and
`SEARCH_EMBEDDING_ENCODER=apps.search.embeddings.SentenceTransformerEncoder`, then run
`search.embed_documents` until `checks.embeddings` is `ok`.

| Item | Value | Source |
|---|---|---|
| Model | `intfloat/multilingual-e5-small` | Spec 04 design |
| Licence | MIT | Hugging Face model metadata (`license:mit`), read 2026-12-15 |
| Dimensions | 384 | model card, matches the `vector(384)` column |
| Parameters | 117,654,272 (F32), about 470 MB of weights | Hugging Face API `safetensors.total` |
| Languages | multilingual, includes Arabic and English | model card |
| Runtime | CPU, batch 64, one model per `bulk` worker process | Spec 04 design |
| Library | `sentence-transformers` 6.3.0 (uploaded 2026-11-11, older than 7 days), Apache-2.0 | PyPI, GitHub LICENSE |

Memory: measured on 2026-12-16: a CPU-only virtualenv with torch and sentence-transformers was
1.6 GB, and the model folder was 466 MB. The `bulk` worker needs headroom for the model plus the
torch runtime. The 4 GB-class single host needs a check before this is switched on. The model must
be on disk before the first request: query embedding has a 150 ms budget, so a cold download or
load would always time out.

Steps for production enablement:

1. `requirements/embeddings.txt` already pins `sentence-transformers==6.3.0` and CPU-only
   `torch==2.15.0+cpu` from the official PyTorch index (both checked against the 7-day rule on
   2026-12-16). Use this file only for the image that serves semantic search, and add a row in
   `docs/dependencies.md` when the production image is built.
2. In that image, download the model at build time (`SentenceTransformer("intfloat/multilingual-e5-small")`
   in a `RUN` step) and set `SEARCH_EMBEDDING_MODEL_PATH` to the cached folder, so the container
   never reaches the network at runtime.
3. Set `SEARCH_EMBEDDINGS_ENABLED=true` and
   `SEARCH_EMBEDDING_ENCODER=apps.search.embeddings.SentenceTransformerEncoder` on the `bulk` and
   `default` workers and the web container (the web process embeds queries).
4. Run `search.embed_documents` until `embeddings.health()["embedded"]` equals `documents`.
5. Evaluate before turning on semantic mode in the UI: Arabic and Egyptian-spelling queries against
   a labelled set, recall@10 with and without vectors. Weights stay fixed until a person changes them.

Open assumption: the e5 models expect the prefixes `query: ` and `passage: `. The encoder adds
them. Verify against the model card when the model is first loaded.

## Database side

`pgvector/pgvector:pg16` provides the `vector` type. Migration `search.0001_extensions` enables
`vector`, `pg_trgm` and `unaccent`. On a Postgres image without pgvector the migration warns and
continues, the embedding column becomes plain text, and vector search stays off. The HNSW index
(`vector_cosine_ops`) is created only when pgvector is present.
