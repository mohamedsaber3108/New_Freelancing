# M4 — Discovery & Matching — Completion Report

Status: **COMPLETE & VERIFIED**

## Scope delivered
Production implementation of the Discovery & Matching domain (blueprint Domain 5 / spec 07),
serving the frontend `discoveryService` + `engagementService` contracts exactly, without any
change to the frontend `src/`.

### New app: `apps/discovery`
- **Models** (`models.py`): `Problem`, `DiscoverySession`, `DiscoveryTurn`, `RoutingDecision`,
  `MatchRequest`, `CandidateMatch`, `MatchFeedback`, `Recommendation` + `Intent`/`Priority`/
  `MatchFeedbackKind` taxonomies. Match requests and candidates are persisted (auditable,
  feed the learning loop).
- **Extraction engine** (`extraction.py`): deterministic intent classification, skill/industry
  extraction against the M2 ontology (names + aliases), budget/timeline heuristics, priority
  detection, confidence scoring, and clarifying questions. Produces the `ExtractedBrief` shape.
- **Solution Router** (`router.py`): maps intent + budget → recommended engagement paths
  (`consultation|service|talent|team|agency|managed_outcome|continuation`) with fit scores,
  why/tradeoffs, cost & week bands. Produces `RoutingOption[]`.
- **Matching engine** (`matching.py`): explainable scoring — hard constraints eliminate, soft
  signals rank (skill / industry / evidence / availability / budget / reliability / recency).
  Emits **score + confidence + risk + typed reasons + missing requirements**. Deterministic and
  auditable now; AI-refinable later via the same interface.
- **Search** (`search.py`): deterministic hybrid (lexical + filters + match signals) over the
  transactional corpus — providers / services / solutions / teams / experts — visibility-filtered.
  Facet counts, interpretation, sorting, and **no-match resolution** (actionable fallbacks, never a
  dead end). Produces `DiscoveryResponse` / `DiscoveryItem`.
- **Blueprint generator** (`blueprint.py`): `build_blueprint(brief, path)` → `SolutionBlueprint`
  (scope, deliverables, roles, milestones w/ payout %, budget band, risks, dependencies,
  acceptance) and `matches_for(brief, path)` → `MatchCandidate[]`.

### Endpoints (all under `/api/v1/`)
- `POST /discovery/search`, `GET /discovery/{id}`
- `POST /engagement/analyze | reply | route | blueprint | matches`
- `GET /search` (unified), `POST /matching/feedback`

### Wiring
- Registered `apps.discovery` in `LOCAL_APPS`; included urls in `config/urls.py`.
- Emits domain events (`discovery.requested`, `discovery.analyzed`, `match.generated`) and audit
  records via the M0 outbox/audit infrastructure. Search is visibility-filtered (respects
  `ProfileVisibility`).

## Verification
- **Migrations**: `discovery.0001_initial` created, applied; `manage.py check` — 0 issues.
- **OpenAPI**: `spectacular` — **0 errors** (only pre-existing M2/M3 SerializerMethodField
  type-hint warnings, none from discovery).
- **Tests**: **76 passed** (51 prior + 25 new): `tests/unit/test_m4_matching.py` (intent,
  extraction, router, matching score/confidence/risk/reasons/ranking) and
  `tests/integration/test_m4_discovery.py` (search shape, visibility exclusion, no-match
  fallbacks, item detail, analyze/route/blueprint/matches contracts).
- **Live HTTP smoke** (runserver): analyze → brief (confidence 95, extracted skills/industry/
  budget/timeline); search → ranked provider (matchScore, reasons, facets, facetCounts); route →
  3 options; blueprint → 4-role/12-week plan, milestone payouts = 100%; matches → scored candidate
  with budgetFit + risk. All 200.
- **Frontend**: `git status --short src/` → **0 changes**. Contract preserved; real API remains
  env-gated.

## Decisions / notes
- `Provider.matchScore` / `matchReasons` on the generic talent list stay contextless (0 / []);
  match scoring is per-query and surfaced through discovery search + `/engagement/matches`, which
  is the correct place for a search-relative score.
- Search corpus = transactional DB behind a stable interface; OpenSearch can be added later without
  changing callers.
