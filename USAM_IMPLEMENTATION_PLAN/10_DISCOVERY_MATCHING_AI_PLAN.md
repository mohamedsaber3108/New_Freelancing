# 10 — Discovery, Matching, Graphs & AI Platform Plan

The intelligence layer. Optimize for **Expected Successful Outcome**, not clicks.

## These are separate capabilities (do not merge)

`Search` (retrieve candidates) ≠ `Discovery` (understand the need) ≠ `Matching` (evaluate
compatibility) ≠ `Ranking` (order) ≠ `Recommendation` (proactive) ≠ `Solution Architecture`
(what combination solves it) ≠ `Team Composition` (who works together).

## Discovery

- Accept natural language / voice transcript / structured request / "I don't know who I need".
- Pipeline: raw input → normalization → language detect → intent classification → problem/
  outcome/constraint/skill/industry/technology extraction → complexity estimation → engagement
  recommendation → search/matching. Every AI-derived field carries confidence + source + model
  version + timestamp.
- Intent taxonomy: FIND_TALENT/SERVICE/SOLUTION/TEAM, GET_CONSULTATION, DIAGNOSE/FIX/BUILD/
  CONTINUE_PROJECT, HIRE_LONG_TERM, MANAGED_OUTCOME, RETAINER, COMPARE_OPTIONS, GET_QUOTE.
- Clarification engine: minimum questions, maximum information gain.
- **Solution Router:** Problem → recommended path (Talent/Service/Consultation/Solution/Team/
  Agency/Managed Outcome/Retainer/Continuation) + alternatives + reason + confidence + missing
  info + no-match handling.

## Search (OpenSearch, hybrid)

- Lexical (BM25) + semantic (vector) + structured filters + graph signals + trust signals →
  candidate retrieval → feature enrichment → ranking → policy/authorization filtering → results.
- Security-trimmed: private/enterprise resources never leak via keyword/vector/autocomplete/
  suggestions. Index is derived data; DB is source of truth; rebuildable from events.
- Search documents for providers/services/solutions/teams/proof/outcomes/orgs. Typo tolerance,
  synonyms, facets, autocomplete via dedicated suggestion strategy.

## Knowledge graphs (persisted, matching foundation)

Skill ontology (aliases/hierarchy/related/prerequisite/substitute), industry graph, technology
graph, role graph, project-similarity, outcome-similarity, provider-performance, reputation,
availability/capacity, demand/supply, pricing graphs.

- **Skill confidence** = claim + evidence + verification + recency + complexity + outcome success
  (evidence beats self-declaration). **Skill recency** weighting (decay), history preserved.

## Matching

- Hard constraints eliminate; soft signals rank. Signals: skill/evidence/industry/technology/
  project-similarity/outcome-similarity/availability/capacity/budget/timeline/language/location/
  reliability/trust/experience/engagement-compatibility.
- Output: candidate + score + confidence (distinct from score) + risk + reasons + strengths +
  missing requirements. **Explainable** ("recommended because: 4 verified skills match, 6 similar
  projects, available in timeline, recent stack usage") — never expose raw model internals or
  chain-of-thought.
- Feedback loop: impression→click→save→shortlist→invite→hire→complete→outcome→repeat; strongest
  signals = accepted work + successful outcomes + repeat relationships (not clicks).
- Cold-start fairness (new providers surface via evidence/verification, not just transaction
  count), anti-gaming, ranking governance (versioned, fair, anti-bias, no protected attributes).

## Team composition & no-match

- Team composer: capability coverage + collaboration + availability + budget + experience +
  prior collaboration + reliability + role coverage; dynamic recomposition on bottleneck/leave.
- **No-match resolution** never returns "0 results": closest matches, missing capability,
  broaden budget/timeline, split project, build a team, consultation, managed sourcing, waitlist.

## AI Platform (interfaces now, provider calls later)

- **AI Control Plane** + **Knowledge Plane**. **Model Gateway** with provider adapters
  (OpenAI/Bedrock/Anthropic) + configurable **model routing** (task/quality/latency/cost/context/
  tenant policy). **Registries:** Model, Agent, Tool, Prompt — all versioned.
- **Structured output** schema-validated (DiscoveryIntent, ProblemAnalysis, SolutionRoute,
  MatchExplanation, Recommendation, SolutionArchitecture, TeamComposition, QuoteDraft,
  ProjectPlan, RiskAssessment, OutcomeAnalysis). Business logic never parses free text.
- **AI usage ledger** (separate from financial ledger) + cost governance (WARN/THROTTLE/
  FALLBACK/BLOCK; per user/workspace/org/agent/feature budgets).
- **Agent runtime:** durable, loop-safe (max steps/tools/duration/tokens/cost), approval-gated,
  audited. Agent identity ≠ user; delegated perms ⊆ owner; tool authz outside model.
- **Memory:** short/long-term, user/org/workspace/project/agent/conversation, with provenance,
  write policy (no free permanent writes), conflict handling.
- **RAG:** question → retrieval policy → search → **authorization before model** → filter → rank
  → context assembly (budget/priority) → model. Document pipeline (upload→scan→extract→chunk→
  metadata→embed→index→permission-tag). No cross-tenant retrieval.
- **Dalel** (primary guide, factual-grounded): user → understand → clarify → route → search →
  match → compare → recommend → action; structured responses (UNDERSTANDING / RECOMMENDATION /
  OPTIONS / WHY / NEXT STEP). Never fabricates provider facts/pricing/reviews. Context-aware but
  permission-bounded. Floating assistant + `/dalel` page + ⌘K command center already in FE.
- **Governance:** golden datasets, offline eval, release gates (shadow→canary→prod→rollback), AI
  observability (traces/prompts/versions/cost/failures/escalations), AI data provenance.

## Sequencing

Build search + graphs + matching (deterministic + feature-based) + AI Control Plane +
registries + Dalel orchestration shell **now**, running on structured/deterministic responses
and existing frontend mocks. Wire real LLM provider calls **after** the core marketplace loop is
stable and verified. Core platform must never hard-depend on an AI provider being available.

## Deliverables (backend repo)

`docs/ai/*`, `RANKING_GOVERNANCE.md`, `AGENT_PERMISSION_MATRIX.md` (shared with `08`),
golden datasets, eval reports.
