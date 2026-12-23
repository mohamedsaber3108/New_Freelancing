import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

// Needs a Node with type stripping (22.6+ with --experimental-strip-types, or 23.6+).
const { aiPollDelay, AI_POLL_LIMIT_MS } = await import("../src/lib/ai-poll.ts");
const { formatTimeLeft } = await import("../src/lib/shortlist-time.ts");
const { phrasesAr } = await import("../src/i18n/phrases.ts");

const read = (p) => readFileSync(new URL(`../${p}`, import.meta.url), "utf8");

// ── Spec 05 task 9: AiRefined, useAiRun, disclosure and revert ──────────────────────────────
test("the poll gap grows from 500 ms and never passes 2 s", () => {
  assert.deepEqual([0, 1, 2, 3, 4, 5, 9].map(aiPollDelay), [500, 750, 1125, 1688, 2000, 2000, 2000]);
  assert.equal(AI_POLL_LIMIT_MS, 20_000);
});

test("AI text always carries the disclosure badge and a way back to the original", () => {
  const src = read("src/components/ai/ai-refined.tsx");
  assert.match(src, /tr\("Drafted with AI"\)/);
  assert.match(src, /data-testid="ai-disclosure"/);
  assert.match(src, /tr\("Revert to the original"\)/);
  assert.match(src, /tr\("Use the AI version"\)/);
  // The badge sits in the branch that shows AI text, next to Revert.
  assert.match(src, /usingAi \? \(\s*<div[^>]*>\s*<AiDisclosureBadge \/>\s*<Button[^>]*onClick=\{\(\) => choose\("baseline"\)\}/);
  // The baseline is what shows until a refined answer exists or after Revert.
  assert.match(src, /refined !== null && refined !== undefined && !reverted/);
});

test("the hook only treats a finished run with disclosure as AI text", () => {
  const src = read("src/hooks/use-ai-run.ts");
  assert.match(src, /run\.status === "done" && run\.disclosure \? run\.refined : null/);
  assert.match(src, /enabled: Boolean\(runId\)/); // no run id, no request
  assert.match(src, /AI_POLL_LIMIT_MS/);
});

test("the AI run service reads the same route the backend serves", () => {
  const ts = read("src/services/ai.ts");
  const py = read("backend/apps/ai/urls.py");
  assert.match(ts, /`\/ai\/runs\/\$\{runId\}`/);
  assert.match(py, /path\("ai\/runs\/<uuid:run_id>"/);
  assert.match(py, /path\("ai\/runs\/<uuid:run_id>\/stream"/);
});

test("the discovery flow and the growth page use the AI components", () => {
  assert.match(read("src/features/engagement/discovery-flow.tsx"), /<AiRefined<ExtractedBrief>/);
  assert.match(read("src/features/freelancer/growth.tsx"), /<AiDisclosureBadge/);
});

// ── Spec 04 task 11: shortlist state, provider invites, fallback banner ────────────────────
const NOW = Date.parse("2026-12-15T10:00:00Z");

test("time left shows hours from 60 minutes and minutes below, never negative", () => {
  assert.equal(formatTimeLeft(null, NOW, "en"), null);
  assert.equal(formatTimeLeft("not a date", NOW, "en"), null);
  assert.equal(formatTimeLeft("2026-12-15T15:00:00Z", NOW, "en"), "in 5 hr.");
  assert.equal(formatTimeLeft("2026-12-15T11:30:00Z", NOW, "en"), "in 1 hr.");
  assert.equal(formatTimeLeft("2026-12-15T10:45:00Z", NOW, "en"), "in 45 min.");
  assert.equal(formatTimeLeft("2026-12-15T09:00:00Z", NOW, "en"), "in 0 min."); // past deadline
});

test("time left follows the active language", () => {
  const ar = formatTimeLeft("2026-12-15T15:00:00Z", NOW, "ar");
  assert.ok(ar && ar !== "in 5 hr." && /[\u0600-\u06FF]/.test(ar), ar);
});

test("the shortlist panel handles collecting and published states and the few-confirmed case", () => {
  const src = read("src/features/discovery/shortlist-status.tsx");
  assert.match(src, /request\.status !== "published"/);
  assert.match(src, /const MIN_CONFIRMED = 3;/);
  assert.match(src, /request\.shortlist\.length < MIN_CONFIRMED/);
  for (const code of ["raise_budget", "fewer_required_skills"]) assert.match(src, new RegExp(code));
});

test("the invite panel answers with one click and only while the request is collecting", () => {
  const src = read("src/features/freelancer/provider-invites.tsx");
  assert.match(src, /invite\.status === "invited" && invite\.requestStatus === "collecting"/);
  assert.match(src, /answer\(true\)/);
  assert.match(src, /answer\(false\)/);
  assert.match(read("src/routes/freelancer.opportunities.tsx"), /<ProviderInvitesPanel \/>/);
  assert.match(read("src/routes/client.matches.tsx"), /<ShortlistPanel/);
});

test("the keyword-fallback banner shows exactly when the API says mode_fallback", () => {
  assert.match(read("src/features/discovery/discovery-page.tsx"), /data\.mode_fallback \? <SemanticFallbackBanner \/> : null/);
  assert.match(read("src/features/discovery/fallback-banner.tsx"), /role="status"/);
});

test("the recruiter service calls the routes the backend serves", () => {
  const ts = read("src/services/recruiter.ts");
  const py = read("backend/apps/search/urls.py");
  assert.match(ts, /"\/discovery\/match-requests"/);
  assert.match(ts, /"\/discovery\/match-invites"/);
  assert.match(ts, /`\/discovery\/match-requests\/\$\{payload\.requestId\}\/respond`/);
  assert.match(py, /"discovery\/match-requests"/);
  assert.match(py, /"discovery\/match-invites"/);
  assert.match(py, /"discovery\/match-requests\/<uuid:request_id>\/respond"/);
});

test("every screen string of both specs has an Arabic phrase", () => {
  const phrases = [
    "Drafted with AI",
    "Revert to the original",
    "Use the AI version",
    "Refining with AI…",
    "Shortlist in progress",
    "Collecting confirmations",
    "Providers invited",
    "Confirmed so far",
    "Time left",
    "Shortlist ready",
    "Fewer than 3 providers confirmed before the deadline.",
    "To get more confirmations, you can:",
    "Raise the budget",
    "Ask for fewer required skills",
    "Allow more time",
    "Earliest start",
    "I am interested",
    "Not available",
    "You confirmed",
    "You declined",
    "Closed",
    "Your answer could not be saved. This request may have closed.",
    "Semantic search is unavailable. Showing keyword results.",
  ];
  const missing = phrases.filter((p) => !String(phrasesAr[p] ?? "").trim());
  assert.deepEqual(missing, []);
});
