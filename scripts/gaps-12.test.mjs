import assert from "node:assert/strict";
import { test } from "node:test";

import { adminKeys, exists, prefixes, read, twoLanguage, usedAdminKeys } from "./lib/admin-keys.mjs";

// Needs a Node with type stripping (22.6+ with --experimental-strip-types, or 23.6+).
const h = await import("../src/features/help/help-logic.ts");
const m = await import("../src/features/admin/content-moderation-logic.ts");
const r = await import("../src/features/admin/runtime-config-logic.ts");
const { helpText } = await import("../src/i18n/help.ts");
const { en: cEn, ar: cAr } = await twoLanguage("src/i18n/admin-content.ts", "contentEn", "contentAr");

const art = (o = {}) => ({
  slug: "refunds", category: "payments-and-refunds", titleEn: "How refunds work", titleAr: "كيف تعمل المبالغ المستردة",
  excerptEn: "Refunds go back to the original payment.", excerptAr: "", publishedAt: "2030-01-01T00:00:00Z", ...o,
});

// ── public help centre ───────────────────────────────────────────────────────────────────────
test("help article text: Arabic when the article has it, English with a notice otherwise", () => {
  assert.deepEqual(h.articleText(art(), "en"), { title: "How refunds work", excerpt: "Refunds go back to the original payment.", fallback: false });
  const ar = h.articleText(art(), "ar");
  assert.equal(ar.title, "كيف تعمل المبالغ المستردة");
  assert.equal(ar.excerpt, "Refunds go back to the original payment."); // no Arabic excerpt: English shown
  assert.equal(ar.fallback, false);
  assert.equal(h.articleText(art({ titleAr: "  " }), "ar").fallback, true);
});

test("help search matches titles and excerpts in either language and is case-insensitive", () => {
  const rows = [art(), art({ slug: "kyc", titleEn: "Verification tiers", excerptEn: "Identity checks", titleAr: "مستويات التوثيق" })];
  assert.deepEqual(h.filterArticles(rows, "REFUND", "en").map((a) => a.slug), ["refunds"]);
  assert.deepEqual(h.filterArticles(rows, "التوثيق", "ar").map((a) => a.slug), ["kyc"]);
  assert.equal(h.filterArticles(rows, "  ", "en").length, 2);
  assert.deepEqual(h.filterArticles(rows, "zzz", "en"), []);
});

test("help articles group by category in a stable order and categories read well", () => {
  const rows = [art({ slug: "b", category: "security" }), art({ slug: "a", category: "payments" }), art({ slug: "c", category: "security" })];
  assert.deepEqual(h.groupByCategory(rows).map((g) => [g.category, g.items.length]), [["payments", 1], ["security", 2]]);
  assert.equal(h.humanCategory("payments-and-refunds"), "Payments and refunds");
  assert.equal(h.humanCategory("general"), "General");
  assert.equal(h.humanCategory(""), "");
});

test("homepage numbers: only known keys, whole numbers, at or above the server minimum", () => {
  const at = "2030-01-01T00:00:00Z";
  const data = {
    minSample: 10,
    metrics: [
      { key: "published_services", value: 12, asOf: at },
      { key: "verified_providers", value: 9, asOf: at }, // below the minimum: dropped
      { key: "milestones_released", value: 10.5, asOf: at }, // not whole: dropped
      { key: "revenue", value: 99999, asOf: at }, // unknown key: dropped
    ],
  };
  assert.deepEqual(h.visibleMetrics(data).map((x) => x.key), ["published_services"]);
  assert.deepEqual(h.visibleMetrics(undefined), []);
  assert.deepEqual(h.visibleMetrics({ minSample: Number.NaN, metrics: data.metrics }), []);
  assert.deepEqual(h.visibleMetrics({ minSample: 10, metrics: "x" }), []);
});

test("homepage metric keys match what the server can send", () => {
  const server = read("backend/apps/helpcentre/services.py");
  for (const k of h.METRIC_KEYS) assert.ok(server.includes(`"${k}"`), k);
});

test("the public help pages call the help centre API and the homepage shows the metrics block", () => {
  const svc = read("src/services/help.ts");
  assert.match(svc, /"\/help\/articles"/);
  assert.match(svc, /\/help\/articles\/\$\{encodeURIComponent\(slug\)\}/);
  assert.match(svc, /"\/public\/homepage-metrics"/);
  const urls = read("backend/apps/helpcentre/urls.py");
  for (const p of ["help/articles", "public/homepage-metrics"]) assert.ok(urls.includes(p), p);
  assert.match(read("src/routes/index.tsx"), /<HomeMetrics \/>/);
  assert.match(read("src/routes/help.tsx"), /component: HelpPage/);
  assert.ok(exists("src/routes/help_.$slug.tsx"));
  // the old fixed topic list (titles with no article behind them) is not on the page any more
  assert.doesNotMatch(read("src/routes/help.tsx"), /helpTopics/);
  assert.doesNotMatch(read("src/features/help/help-page.tsx"), /helpTopics/);
});

test("the help article page renders plain text only", () => {
  const page = read("src/features/help/help-article-page.tsx");
  assert.doesNotMatch(page, /dangerouslySetInnerHTML/);
  assert.match(page, /split\(\/\\n\{2,\}\/\)/);
});

test("help text: Arabic has exactly the English keys and every value has Arabic letters", () => {
  assert.deepEqual(Object.keys(helpText.en).sort(), Object.keys(helpText.ar).sort());
  for (const [k, v] of Object.entries(helpText.ar)) assert.ok(v.trim() && /[\u0600-\u06FF]/.test(v), k);
});

// ── moderation of reviews, messages and profiles ─────────────────────────────────────────────
test("content moderation: actions per status match the server rules", () => {
  assert.deepEqual(m.contentActions("review", "held"), ["approve", "reject"]);
  assert.deepEqual(m.contentActions("review", "submitted"), ["hide"]);
  assert.deepEqual(m.contentActions("review", "hidden"), ["restore"]);
  assert.deepEqual(m.contentActions("review", "rejected"), []);
  assert.deepEqual(m.contentActions("message", "flagged"), ["dismiss", "remove"]);
  assert.deepEqual(m.contentActions("message", "removed"), ["restore"]);
  assert.deepEqual(m.contentActions("profile", "flagged"), ["dismiss", "hide"]);
  assert.deepEqual(m.contentActions("profile", "hidden"), ["restore"]);
  const server = read("backend/apps/marketplace/content_moderation.py");
  for (const a of ["approve", "reject", "hide", "restore", "dismiss", "remove"]) assert.ok(server.includes(`"${a}"`), a);
});

test("content moderation: reject, hide and remove need a reason, like the server says", () => {
  for (const a of ["reject", "hide", "remove"]) assert.equal(m.reasonRequired(a), true, a);
  for (const a of ["approve", "restore", "dismiss"]) assert.equal(m.reasonRequired(a), false, a);
  const server = read("backend/apps/marketplace/content_moderation.py");
  assert.match(server, /"reject": \("held", "rejected", True\)/);
  assert.match(server, /"remove": \("flagged", "removed", True\)/);
  assert.match(server, /"hide": \(\("live", "flagged"\), "hidden", True\)/);
});

test("content moderation: queue statuses and defaults exist on the server", () => {
  const server = read("backend/apps/marketplace/content_moderation.py");
  for (const [kind, list] of Object.entries(m.CONTENT_STATUSES)) {
    for (const s of list) assert.ok(server.includes(`"${s}"`), `${kind}/${s}`);
  }
  assert.deepEqual(m.DEFAULT_STATUS, { review: "held", message: "flagged", profile: "flagged" });
});

test("moderation page has a tab per kind and the decision services call the server routes", () => {
  const page = read("src/features/admin/moderation-page.tsx");
  assert.match(page, /const KINDS = \["service", "review", "message", "profile"\]/);
  assert.match(page, /<ContentModeration/);
  const svc = read("src/services/staff-control.ts");
  assert.match(svc, /\/staff\/moderation\/content"/);
  assert.match(svc, /\/staff\/moderation\/content\/\$\{kind\}\/\$\{id\}\/decision/);
  assert.match(read("backend/apps/marketplace/urls.py"), /staff\/moderation\/content\/<str:kind>\/<uuid:uuid>\/decision/);
});

// ── runtime config ───────────────────────────────────────────────────────────────────────────
test("AI budget input: 0 to 100000, at most 2 decimals", () => {
  assert.equal(r.checkBudget("2.25"), null);
  assert.equal(r.checkBudget("0"), null);
  for (const bad of ["-1", "100001", "abc", "", "1.234"]) assert.notEqual(r.checkBudget(bad), null, bad);
  assert.deepEqual([...r.AI_BUDGET_KEYS], ["user_daily", "org_monthly", "engine_daily", "global_monthly"]);
  assert.match(read("backend/apps/core/runtime_config.py"), /AI_BUDGET_KEYS = \("user_daily", "org_monthly", "engine_daily", "global_monthly"\)/);
});

test("exploration share input: 0 to 0.5", () => {
  assert.equal(r.checkShare("0"), null);
  assert.equal(r.checkShare("0.5"), null);
  for (const bad of ["0.51", "-0.1", "x", ""]) assert.notEqual(r.checkShare(bad), null, bad);
  assert.match(read("backend/apps/core/runtime_config.py"), /EXPLORATION_MAX = Decimal\("0\.5"\)/);
});

test("ranking weights must be 0 to 1 and add up to 1", () => {
  const even = { a: "0.5", b: "0.5" };
  assert.deepEqual(r.checkWeights(even), {});
  assert.ok("_sum" in r.checkWeights({ a: "0.5", b: "0.6" }));
  assert.ok("b" in r.checkWeights({ a: "0.5", b: "-0.5" }));
  assert.ok("a" in r.checkWeights({ a: "x", b: "1" }));
  assert.deepEqual(r.toWeights({ a: "0.25" }), { a: 0.25 });
  assert.deepEqual(r.changedOnly({ a: "1", b: "3" }, { a: "1", b: "2" }), { b: "3" });
  assert.match(read("backend/apps/search/models.py"), /Weights must add up to 1/);
});

test("payout schedule input: day 0 to 6 and hour 0 to 23", () => {
  assert.deepEqual(r.checkPayout("1", "4"), {});
  assert.ok("dayOfWeek" in r.checkPayout("7", "4"));
  assert.ok("hour" in r.checkPayout("1", "24"));
  assert.ok("hour" in r.checkPayout("1", "x"));
  assert.match(read("backend/apps/staffapi/admin_ops.py"), /PAYOUT_TASK = "usam-process-payouts"/);
});

test("config page shows the runtime forms, not read-only budgets", () => {
  const page = read("src/features/admin/config-page.tsx");
  assert.match(page, /<RuntimeConfigForms/);
  assert.doesNotMatch(page, /readOnly/);
  assert.match(read("src/services/staff-control.ts"), /\/staff\/config\/runtime/);
  assert.match(read("backend/apps/staffapi/urls.py"), /staff\/config\/runtime/);
});

// ── staff MFA rollout, user detail ───────────────────────────────────────────────────────────
test("the staff MFA page shows whether enforcement can be turned on safely", () => {
  assert.match(read("backend/apps/staffapi/admin_ops.py"), /"readyToRequire": missing == 0 and bool\(rows\)/);
  assert.match(read("src/features/admin/staff-mfa-page.tsx"), /readyToRequire/);
});

test("user detail shows risk signals and sessions without IP addresses", () => {
  const ser = read("backend/apps/staffapi/serializers.py");
  assert.match(ser, /risk_signals/);
  assert.match(ser, /IP address and location are left out/);
});

// ── text ─────────────────────────────────────────────────────────────────────────────────────
test("admin content text: Arabic has exactly the English keys, Arabic letters in every value", () => {
  assert.deepEqual(Object.keys(cEn).sort(), Object.keys(cAr).sort());
  for (const [k, v] of Object.entries(cAr)) assert.ok(v.trim() && /[\u0600-\u06FF]/.test(v), k);
});

test("moderation, content and runtime config components only use admin keys that exist", () => {
  const known = adminKeys();
  for (const file of [
    "src/features/admin/content-moderation.tsx",
    "src/features/admin/runtime-config.tsx",
    "src/features/admin/moderation-page.tsx",
    "src/features/admin/config-page.tsx",
  ]) {
    for (const key of usedAdminKeys(file)) assert.ok(known.has(key), `${file}: ${key}`);
    for (const prefix of prefixes(file)) assert.ok([...known].some((k) => k.startsWith(prefix)), `${file}: ${prefix}`);
  }
});
