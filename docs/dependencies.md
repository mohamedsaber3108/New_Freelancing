# Backend dependencies

Source of truth: `backend/requirements/*.txt`. Python 3.12 (Docker images use `python:3.12-slim`).
Versions below match the files at the time of the platform upgrade (spec 02). If they differ, the
requirements files win.

Upgrade rule: do not take a release younger than 7 days. Pick the newest release at least 7 days old
that is outside any security advisory range, then run the full backend test suite.

## base.txt (all environments)

| Package | Pin | Why |
|---|---|---|
| Django | 5.2.20 | Web framework. 5.2 is the LTS line (security fixes into 2028). |
| djangorestframework | 3.18.3 | REST API layer. Supports Django 5.2. |
| djangorestframework-simplejwt | 5.5.1 | JWT access and refresh tokens. |
| django-allauth | 65.23.1 | Registration, email verification, password reset, Google sign-in. Uses `ACCOUNT_LOGIN_METHODS` and `ACCOUNT_SIGNUP_FIELDS`; the old `ACCOUNT_*_REQUIRED` keys are removed. |
| cryptography | 44.0.0 | Needed by allauth Google sign-in to verify JWTs. |
| PyJWT | 2.13.0 | JWT handling for allauth social login. |
| drf-spectacular | 0.30.0 | OpenAPI 3 schema and Swagger at `/api/docs/`. |
| drf-spectacular-sidecar | 2026.10.1 | Swagger and Redoc assets bundled with the app (no CDN). |
| django-filter | 26.2 | List filtering on API views. |
| django-cors-headers | 4.9.0 | CORS allow-list from env. |
| python-decouple | 3.8 | Reads settings from environment variables. |
| dj-database-url | 2.3.0 | Parses `DATABASE_URL`. |
| psycopg[binary] | 3.2.10 | PostgreSQL driver (psycopg 3). Stays on 3.2.x. |
| celery | 5.4.0 | Background jobs and beat scheduler. |
| kombu | 5.6.2 | Celery messaging. Kept below 5.7, which needs redis-py 6.1 or newer. |
| redis | 5.2.1 | Broker, cache and locks client. |
| django-redis | 5.4.0 | Django cache backend on Redis. |
| Pillow | >=11.1,<13 | Avatar and upload image handling. |
| whitenoise | 6.8.2 | Serves static files from Gunicorn. |
| django-unfold | 0.110.1 | Admin theme. Newer 0.111+ needs Python 3.13, so 0.110.1 is the newest for 3.12. |
| django-storages | 1.14.4 | Object storage abstraction (S3-ready, local fallback). |
| stripe | 11.4.1 | Stripe SDK, used only when `PAYMENT_GATEWAY=stripe`. |
| httpx | 0.28.1 | HTTP client for the LLM provider (`AI_PROVIDER=llm`) the Paymob adapter (`PAYMENT_GATEWAY=paymob`) and the MPGS adapter (`PAYMENT_GATEWAY=mpgs`, no SDK). No new package for spec 06. Invoices and contracts are also written as PDFs (see the PDF rows below). |

## production.txt (adds to base)

| Package | Pin | Why |
|---|---|---|
| gunicorn | 23.0.0 | WSGI server. |
| boto3 | 1.35.90 | S3 and SES. |
| sentry-sdk | 2.19.2 | Error tracking, only active when `SENTRY_DSN` is set. |
| python-json-logger | 3.2.1 | Structured logs. |

## development.txt and test.txt

development: gunicorn, django-extensions, ipython.
test: pytest, pytest-django, factory-boy, freezegun, coverage, pytest-cov, flake8, black, isort,
bandit, pip-audit. These never ship in the production image.

## Frontend

`three`, `@react-three/fiber`, `@react-three/drei` and `@types/three` were removed: nothing under
`src/`, `e2e/` or `scripts/` imports them. Frontend versions are in `package.json`.
`bun.lock` still lists them until someone with bun regenerates it; the Docker build uses npm.

### Runtime dependencies (`dependencies` in `package.json`)

The range is what `package.json` allows; the installed version is in `package-lock.json`. A test
(`scripts/hygiene.test.mjs`) fails when a runtime dependency is missing from this table.

| Package | Range | Purpose | Licence |
|---|---|---|---|
| @dnd-kit/core | 6.3.1 | Task board drag and drop with pointer and keyboard sensors (Spec 08 task 7). Published 2024-12-05. Alternative: native HTML drag and drop (no keyboard path). Brings @dnd-kit/utilities 3.2.2 and @dnd-kit/accessibility 3.1.1 (MIT). | MIT |
| @dnd-kit/sortable | 10.0.0 | Sortable lists for the task board columns. Published 2024-12-04. | MIT |
| @fontsource/inter-tight | ^5.3.0 | Latin UI font, served from our own files (no remote font host). | OFL-1.1 |
| @fontsource/readex-pro | ^5.3.0 | Arabic UI font, served from our own files. | OFL-1.1 |
| @hookform/resolvers | ^5.2.2 | Connects zod schemas to react-hook-form. | MIT |
| @radix-ui/react-accordion | ^1.2.12 | Accessible accordion primitive (Radix UI). | MIT |
| @radix-ui/react-alert-dialog | ^1.1.15 | Accessible alert dialog primitive (Radix UI). | MIT |
| @radix-ui/react-aspect-ratio | ^1.1.8 | Accessible aspect ratio primitive (Radix UI). | MIT |
| @radix-ui/react-avatar | ^1.1.11 | Accessible avatar primitive (Radix UI). | MIT |
| @radix-ui/react-checkbox | ^1.3.3 | Accessible checkbox primitive (Radix UI). | MIT |
| @radix-ui/react-collapsible | ^1.1.12 | Accessible collapsible primitive (Radix UI). | MIT |
| @radix-ui/react-context-menu | ^2.2.16 | Accessible context menu primitive (Radix UI). | MIT |
| @radix-ui/react-dialog | ^1.1.15 | Accessible dialog primitive (Radix UI). | MIT |
| @radix-ui/react-dropdown-menu | ^2.1.16 | Accessible dropdown menu primitive (Radix UI). | MIT |
| @radix-ui/react-hover-card | ^1.1.15 | Accessible hover card primitive (Radix UI). | MIT |
| @radix-ui/react-label | ^2.1.8 | Accessible label primitive (Radix UI). | MIT |
| @radix-ui/react-menubar | ^1.1.16 | Accessible menubar primitive (Radix UI). | MIT |
| @radix-ui/react-navigation-menu | ^1.2.14 | Accessible navigation menu primitive (Radix UI). | MIT |
| @radix-ui/react-popover | ^1.1.15 | Accessible popover primitive (Radix UI). | MIT |
| @radix-ui/react-progress | ^1.1.8 | Accessible progress primitive (Radix UI). | MIT |
| @radix-ui/react-radio-group | ^1.3.8 | Accessible radio group primitive (Radix UI). | MIT |
| @radix-ui/react-scroll-area | ^1.2.10 | Accessible scroll area primitive (Radix UI). | MIT |
| @radix-ui/react-select | ^2.2.6 | Accessible select primitive (Radix UI). | MIT |
| @radix-ui/react-separator | ^1.1.8 | Accessible separator primitive (Radix UI). | MIT |
| @radix-ui/react-slider | ^1.3.6 | Accessible slider primitive (Radix UI). | MIT |
| @radix-ui/react-slot | ^1.2.4 | Accessible slot primitive (Radix UI). | MIT |
| @radix-ui/react-switch | ^1.2.6 | Accessible switch primitive (Radix UI). | MIT |
| @radix-ui/react-tabs | ^1.1.13 | Accessible tabs primitive (Radix UI). | MIT |
| @radix-ui/react-toggle | ^1.1.10 | Accessible toggle primitive (Radix UI). | MIT |
| @radix-ui/react-toggle-group | ^1.1.11 | Accessible toggle group primitive (Radix UI). | MIT |
| @radix-ui/react-tooltip | ^1.2.8 | Accessible tooltip primitive (Radix UI). | MIT |
| @resvg/resvg-js | ^2.6.2 | Server only: draws the generated Open Graph card (SVG from satori) to a 1200x630 PNG, `src/server/og-image.ts` (Spec 15 task 1). 2.6.2 published 2024-03-26; the newer 2.7.0 builds are alphas. Prebuilt native binary per platform (optional dependencies, about 2.5 MB for the one installed); not in the browser bundle. Alternative: @vercel/og (wraps the same two libraries plus a wasm build). | MPL-2.0 |
| @tailwindcss/vite | ^4.2.1 | Tailwind CSS plugin for the Vite build. | MIT |
| @tanstack/react-query | ^5.101.1 | Server-state cache, retries and polling for API calls. | MIT |
| @tanstack/react-router | 1.170.18 | File-based, type-safe routing. | MIT |
| @tanstack/react-start | 1.168.32 | Full-stack app framework around the router (SSR build). | MIT |
| @tanstack/router-plugin | 1.168.23 | Generates the route tree at build time. | MIT |
| class-variance-authority | ^0.7.1 | Variant classes for UI components. | Apache-2.0 |
| clsx | ^2.1.1 | Joins class names conditionally. | MIT |
| cmdk | ^1.1.1 | Command palette component. | MIT |
| date-fns | ^4.1.0 | Date formatting and maths. | MIT |
| embla-carousel-react | ^8.6.0 | Carousel component. | MIT |
| input-otp | ^1.4.2 | One-time-code input. | MIT |
| @sentry/react | ^11.24.0 | Browser error reports, started only when VITE_SENTRY_DSN is set; loaded with a dynamic import (Spec 13 task 6). | MIT |
| @uppy/core | ^6.3.2 | File picker core (Spec 07 task 10); uploads go through our own uploader to the apps/files API. | MIT |
| @uppy/dashboard | ^6.0.3 | The picker window with previews and progress (Spec 07 task 10). Pinned to a thumbnail-generator 6.0.2 override: 6.0.3 was under 7 days old. | MIT |
| @uppy/locales | ^5.3.2 | Arabic and English strings for the picker (Spec 07 task 10). | MIT |
| livekit-client | ^2.26.2 | Browser side of video calls, loaded only when someone joins; calls are off by default (Spec 07 task 11). | Apache-2.0 |
| lucide-react | ^1.88.0 | Icon set. | ISC |
| motion | ^13.2.0 | Animation. | MIT |
| react | ~19.2.0 | UI library. | MIT |
| react-day-picker | ^9.14.0 | Date picker calendar. | MIT |
| react-dom | ~19.2.0 | React renderer for the browser and server. | MIT |
| react-hook-form | ^7.71.2 | Form state and validation. | MIT |
| react-resizable-panels | ^4.6.5 | Resizable split panels. | MIT |
| recharts | ^3.11.3 | Charts. | MIT |
| satori | ^0.64.3 | Server only: lays out the Open Graph card (HTML/CSS-like tree to SVG) with the vendored Readex Pro fonts (`src/server/og-fonts/`, OFL-1.1, licence in `OFL.txt`). 0.64.3 published 2026-12-01 (0.65.0 of 2026-12-13 is under 7 days old). Loaded with a dynamic import only when a card is rendered; not in the browser bundle. Alternative: hand-written SVG (no text wrapping or Arabic shaping). | MPL-2.0 |
| sonner | ^2.0.7 | Toast notifications. | MIT |
| tailwind-merge | ^3.5.0 | Resolves conflicting Tailwind classes. | MIT |
| tailwindcss | ^4.2.1 | Utility CSS framework and design tokens. | MIT |
| tw-animate-css | ^1.3.4 | Animation utilities for Tailwind. | MIT |
| vaul | ^1.1.2 | Drawer / bottom-sheet component. | MIT |
| vite-tsconfig-paths | ^6.0.2 | Lets Vite use the tsconfig path aliases. | MIT |
| zod | ^4.6.7 | Runtime schema validation for forms and API data. | MIT |
| zustand | ^5.0.15 | Small client-side state stores. | MIT |

# Dependencies added by programme specs

| Package | Version | Purpose | Licence | Alternative | Runtime cost |
|---|---|---|---|---|---|
| django-fsm-2 | 4.2.4 | Model state machines with `TransitionNotAllowed` (Spec 03). 4.3.0 was not used: pip resolves it together with Django 6, and Django is pinned elsewhere. | MIT | Hand-written status checks (what the repo had) | Pure Python, no tables |
| django-waffle | 5.0.0 | Runtime feature switches that staff change in the admin flags screen (Spec 12). A switch row overrides the env default; no row means the env default. 6.0.0 was published less than 7 days ago, so 5.0.0 is used. | BSD-3-Clause | A hand-made flag table (more code to keep) | 3 small tables, one cached read per check |
| django-celery-beat | 2.9.0 | DB-backed Celery Beat schedules that staff can view and pause in Django admin (Spec 03). Pulls python-crontab, cron-descriptor, django-timezone-field. | BSD-3-Clause | Static `CELERY_BEAT_SCHEDULE` dict (what the repo had) | 4 small tables, one DB read per beat tick |

## Spec 04 (search): no new Python package in this change

`apps/search` uses only what is already installed. It avoids `django.contrib.postgres` and the
`pgvector` Python package on purpose (portable columns in `apps/search/fields.py`), so tests run on
SQLite.

Planned, NOT installed, not in any requirements file (details in `docs/search-embeddings.md`):

| Package | Version | Purpose | Licence | Alternative | Runtime cost |
|---|---|---|---|---|---|
| sentence-transformers | 6.3.0 (uploaded 2026-11-11) | Run `intfloat/multilingual-e5-small` (MIT, 384 dims) for semantic search, in the `bulk` worker image only. | Apache-2.0 | ONNX runtime with the same model; a hosted embedding API (not preferred: PII and cost) | Pulls torch (large CPU wheel); model about 470 MB in RAM per worker process |

Infrastructure change in the same spec: the `db` image moves from `postgres:16-alpine` to
`pgvector/pgvector:pg16` (Postgres 16 with the vector extension; Debian based). See `deploy/RUNBOOK.md`.
| anthropic | 2.18.0 | Official Anthropic SDK for the AI gateway adapter (Spec 05): structured outputs, prompt caching, Message Batches. Imported only when an engine is configured with `adapter=anthropic`; no key is stored anywhere. Released 2026-12-07; 2.19.0 (2026-12-09) and newer were under the 7-day rule. | Apache-2.0 | `openai_compatible` adapter over httpx (already shipped) | Pure Python. Pulls pydantic 2.14.4, pydantic-core, httpx2 2.18.1, httpcore2, jiter, docstring-parser, opentelemetry-api, sniffio, truststore, annotated-types, typing-inspection (resolved by pip, not individually pinned; check their upload dates before the first deploy that installs them). Adds roughly 25 MB to the image. |
| channels | 4.3.2 (2025-11-20) | WebSocket consumers and groups for `/ws/` (Spec 07). | BSD-3-Clause | Server-sent events over plain Django (no two-way typing or read events) | Pure Python; one asyncio consumer per open socket |
| channels-redis | 4.3.0 (2025-07-22) | Redis channel layer so web, Celery workers and the `asgi` service share groups (Spec 07). Pulls msgpack. | BSD-3-Clause | In-memory layer (one process only, used in dev and tests) | Redis DB 3, a few keys per group, expiry 30 s |
| daphne | 4.2.3 (2026-07-21) | ASGI server for the `asgi` compose service (Spec 07). Pulls Twisted, autobahn. | BSD-3-Clause | uvicorn (the design names it; daphne is Channels' own server and needs no second ASGI stack) | About 100 MB RAM idle; limit 512 MB in compose |
| django-anymail | 15.3 (2026-11-24) | SES email backend and bounce/complaint webhooks (Spec 07). Inactive unless `EMAIL_BACKEND` names an anymail backend. | BSD-3-Clause | boto3 `send_raw_email` by hand (no webhook parsing) | Pure Python; webhook route is mounted only when `ANYMAIL_WEBHOOK_SECRET` is set |
All four were published at least 7 days before they were pinned. `pip check` is clean with
Django 5.2.20 and redis 5.2.1.

## embeddings.txt (optional, not installed in CI or in the default image)

| Package | Pin | Why |
|---|---|---|
| sentence-transformers | 6.3.0 | Loads `intfloat/multilingual-e5-small` for semantic search (Spec 04 task 5). Apache-2.0. Uploaded 2026-11-11 (older than 7 days on 2026-12-15). Alternative: keep `HashingEncoder` for tests and run keyword search only. Runtime cost: pulls torch (hundreds of MB), about 0.5 GB RAM for the weights. Only the image built with `PRELOAD_EMBEDDING_MODEL=true` installs it. |
## Observability (Spec 13)

| Package | Version | Purpose | Licence | Alternative | Runtime cost |
|---|---|---|---|---|---|
| django-prometheus | 2.5.0 (2026-05-26) | `/metrics` endpoint and request middleware. Loaded only when `METRICS_ENABLED=true`; the route answers 404 otherwise and is internal-only (see `apps/core/metrics.py`). | Apache-2.0 | Hand-written exporter on prometheus-client | Small per-request timing; nothing when off |
| prometheus-client | 0.26.0 (2026-07-24) | Metrics registry used by django-prometheus. | Apache-2.0 | none needed | Few MB RAM |

## Frontend development tools (Spec 02, 07, 14; `devDependencies`, never shipped to users)

| Package | Version | Purpose | Licence | Alternative | Runtime cost |
|---|---|---|---|---|---|
| knip | ^6.53.0 | Finds unused files and dependencies; a CI step (`npm run knip`, config `knip.jsonc`). | ISC | depcheck (less complete) | none, build time only |
| openapi-typescript | ^7.13.0 | Turns the backend OpenAPI schema into `src/types/api.gen.ts` (`npm run gen:api`). | MIT | Hand-written types (drift) | none, types only |
| @lhci/cli | ^0.16.1 | Lighthouse CI with the spec 14 budgets (`npm run lhci`, `lighthouserc.json`). Pulls Lighthouse and puppeteer-core; needs Chrome. | Apache-2.0 | Manual Lighthouse runs | none, CI only |

Spec 02 task 2.3 to 2.5 moved recharts 2 to 3, lucide-react 0.x to 1.x and zod 3 to 4. `@tanstack/zod-adapter`
was removed: it supports zod 3 only, and the router now takes the zod 4 schema directly.

## PDF with real text (spec 08 task 5, spec 06 task 10)

| Package | Version | Purpose | Licence | Alternative | Runtime cost |
|---|---|---|---|---|---|
| reportlab | 5.1.0 | Writes the contract and invoice PDFs with an embedded font subset and a text map, so the text can be selected and searched. `invariant` mode keeps the bytes the same for the same input (the stored SHA-256 stays reproducible). Released 2026-10-22. 5.1.1 and later need Pillow 13, outside our `<13` range. | BSD-3-Clause | WeasyPrint (needs Pango and Cairo system libraries) | Pure Python plus Pillow. About 3 MB. |
| arabic-reshaper | 3.1.0 | Joins Arabic letters into their connected forms before drawing. Released 2026-11-02. | MIT | none lighter | Pure Python. |
| python-bidi | 0.6.12 | Puts mixed Arabic and Latin lines in visual order. Released 2026-10-20. | MIT | none lighter | Compiled wheel, small. |

Font: `backend/assets/fonts/NotoNaskhArabic.ttf` (Noto Naskh Arabic, SIL Open Font License 1.1, text in
`OFL.txt` beside it). Set `PDF_FONT_PATH` to use another Arabic-capable TrueType font. The Arabic font has no Latin
letters, so Latin text and digits in an Arabic document are drawn with Helvetica.
