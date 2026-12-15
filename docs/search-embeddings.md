# Search embeddings: what ships, and the plan for the real model

Spec 04 task 5. Status: the engine and the encoder interface are in the repo and tested. The real
model is not installed and not downloaded. Nothing here pulls torch.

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
  Dockerfile runs it only with `--build-arg PRELOAD_EMBEDDING_MODEL=true`
  (installs `requirements/embeddings.txt` first). That step is untested: no image was built.

## Real model plan (BLOCKED-OWNER: not downloaded)

The build host had about 3 GB of disk free and under 1 GB of free RAM, so the model, torch and
`sentence-transformers` were not installed or downloaded. To enable it, on a host with room (at
least 4 GB free disk, 2 GB free RAM for the `bulk` worker): build the image with
`PRELOAD_EMBEDDING_MODEL=true`, set `SEARCH_EMBEDDING_MODEL_PATH`, `SEARCH_EMBEDDINGS_ENABLED=true`
and `SEARCH_EMBEDDING_ENCODER=apps.search.embeddings.SentenceTransformerEncoder`, then run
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

Memory: about 0.5 GB for the weights plus torch runtime overhead. torch itself is several hundred
MB to over 1 GB on disk for the CPU wheel. These two figures are estimates, not measured here. The
`bulk` worker needs headroom for them, and the 4 GB-class single host needs a check before this is
switched on. The model must be on disk before the first request: query embedding has a 150 ms
budget, so a cold download or load would always time out.

Steps for a later PR:

1. Add `sentence-transformers==6.3.0` (re-check the 7-day rule on the day) to a separate
   requirements file used only by the `bulk` worker image, and a row in `docs/dependencies.md`.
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
