/**
 * Render tests for the shared components (Spec 14 task 4). Vite loads the .tsx files on the
 * server (with the "@/" alias), React renders them with renderToString, and the tests read the HTML.
 * No browser: effects do not run, so states that need a browser event are covered by their pure parts.
 */
import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { fileURLToPath } from "node:url";

import { createServer } from "vite";

const root = fileURLToPath(new URL("..", import.meta.url));
let vite;
let React;
let html;
let mods;

before(async () => {
  vite = await createServer({
    root,
    configFile: false,
    logLevel: "silent",
    appType: "custom",
    server: { middlewareMode: true, hmr: false, ws: false },
    resolve: { alias: { "@": `${root}src` } },
    optimizeDeps: { noDiscovery: true, include: [] },
  });
  React = (await import("react")).default;
  html = (await import("react-dom/server")).renderToString;
  const load = (p) => vite.ssrLoadModule(p);
  mods = {
    states: await load("/src/components/states/state-views.tsx"),
    pill: await load("/src/components/ui/status-pill.tsx"),
    timeline: await load("/src/components/ui/timeline.tsx"),
    table: await load("/src/components/ui/data-table.tsx"),
    ai: await load("/src/components/ai/ai-refined.tsx"),
    i18n: await load("/src/i18n/provider.tsx"),
    extras: await load("/src/components/seo/landing-extras.tsx"),
    query: await import("@tanstack/react-query"),
  };
});

after(async () => {
  await vite?.close();
});

const h = (...a) => React.createElement(...a);
const page = (node) => {
  const client = new mods.query.QueryClient();
  // React puts <!-- --> between adjacent text pieces; drop them so assertions read plain text.
  return html(
    h(mods.query.QueryClientProvider, { client }, h(mods.i18n.I18nProvider, null, node)),
  ).replace(/<!-- -->/g, "");
};

test("PageSkeleton is a busy status region with one grid of cards and a labelled name", () => {
  const out = page(h(mods.states.PageSkeleton, { cards: 4 }));
  assert.match(out, /role="status"/);
  assert.match(out, /aria-busy="true"/);
  assert.match(out, /aria-label="[^"]+"/);
});

test("OfflineBanner renders nothing while online (the server snapshot is online)", () => {
  assert.equal(page(h(mods.states.OfflineBanner)), "");
});

test("OfflineState offers a retry button", () => {
  const out = page(h(mods.states.OfflineState, { onRetry: () => {} }));
  assert.match(out, /<button/);
});

test("StatusPill shows a readable label and a tone class", () => {
  const out = page(h(mods.pill.StatusPill, { status: "in_review_now" }));
  assert.match(out, /in review now/);
  assert.match(out, /capitalize/);
});

test("StatusPill for a moderation state shows English and Arabic text with an icon, not colour alone", () => {
  const out = page(h(mods.pill.StatusPill, { status: "rejected" }));
  assert.match(out, /Rejected/);
  assert.match(out, /مرفوض/);
  assert.match(out, /<svg[^>]*aria-hidden="true"/);
});

test("Timeline is an ordered list; time and detail show only when given; text is direction-safe", () => {
  const out = page(
    h(mods.timeline.Timeline, {
      items: [
        { id: "1", title: "Signed", at: "Today", detail: "Both parties" },
        { id: "2", title: "Funded" },
      ],
    }),
  );
  assert.match(out, /^<ol/);
  assert.equal((out.match(/<li/g) ?? []).length, 2);
  assert.match(out, /Today/);
  assert.match(out, /Both parties/);
  assert.match(out, /<bdi dir="auto">Signed/);
  assert.match(out, /border-s/);
});

const rows = [
  { id: "a", name: "Alpha", amount: 5 },
  { id: "b", name: "Beta", amount: 2 },
];
const columns = [
  { id: "name", header: "Name", cell: (r) => r.name, value: (r) => r.name },
  { id: "amount", header: "Amount", cell: (r) => String(r.amount) },
];

test("DataTable renders a captioned table with column scopes, sortable headers and a card list for phones", () => {
  const out = page(
    h(mods.table.DataTable, { rows, columns, rowId: (r) => r.id, caption: "Orders" }),
  );
  assert.match(out, /<caption class="sr-only">Orders<\/caption>/);
  assert.match(out, /<th[^>]*scope="col"[^>]*><button/);
  assert.match(out, /Alpha/);
  assert.match(out, /<ul class="space-y-2 md:hidden"/);
  assert.match(out, /1–2 of 2/);
});

test("DataTable shows the empty state when there are no rows, and a busy skeleton while loading", () => {
  const empty = page(
    h(mods.table.DataTable, {
      rows: [],
      columns,
      rowId: (r) => r.id,
      caption: "Orders",
      emptyTitle: "No orders",
    }),
  );
  assert.match(empty, /No orders/);
  assert.ok(!/<table/.test(empty));
  const busy = page(
    h(mods.table.DataTable, {
      rows,
      columns,
      rowId: (r) => r.id,
      caption: "Orders",
      loading: true,
    }),
  );
  assert.match(busy, /aria-busy/);
  assert.ok(!/<table/.test(busy));
});

test("DataTable pages the rows and adds a select column only when bulk actions exist", () => {
  const many = Array.from({ length: 25 }, (_, i) => ({ id: `r${i}`, name: `Row${i}`, amount: i }));
  const out = page(
    h(mods.table.DataTable, {
      rows: many,
      columns,
      rowId: (r) => r.id,
      caption: "T",
      pageSize: 10,
    }),
  );
  assert.match(out, /1–10 of 25/);
  assert.match(out, /Page 1 \/ 3/);
  assert.ok(!/Select all rows/.test(out));
  const bulk = page(
    h(mods.table.DataTable, {
      rows,
      columns,
      rowId: (r) => r.id,
      caption: "T",
      bulkActions: () => null,
    }),
  );
  assert.match(bulk, /Select all rows on this page/);
});

test("AiRefined shows the baseline at once, with no AI badge when no run was queued", () => {
  const out = page(
    h(mods.ai.AiRefined, {
      runId: null,
      baseline: h("p", null, "Plain answer"),
      render: (r) => h("p", null, String(r)),
    }),
  );
  assert.match(out, /Plain answer/);
  assert.match(out, /data-testid="ai-refined"/);
  assert.ok(!/data-testid="ai-disclosure"/.test(out));
});

test("the AI disclosure badge carries the mandatory label", () => {
  const out = page(h(mods.ai.AiDisclosureBadge));
  assert.match(out, /data-testid="ai-disclosure"/);
  assert.match(out, /Drafted with AI/);
});

test("no route file has a raw table: data lists use the shared DataTable", async () => {
  const { readdirSync, readFileSync } = await import("node:fs");
  const dir = `${root}src/routes`;
  const raw = readdirSync(dir).filter((f) =>
    /<table|<Table\b/.test(readFileSync(`${dir}/${f}`, "utf8")),
  );
  assert.deepEqual(raw, []);
  for (const f of [
    "discover.shortlist.tsx",
    "freelancer.earnings.tsx",
    "freelancer.invoices.tsx",
  ]) {
    assert.match(readFileSync(`${dir}/${f}`, "utf8"), /<DataTable/);
  }
});

// ── /hire/$skill/$city blocks (Spec 15 task 4) ──────────────────────────────
const faq = (slug, over = {}) => ({
  slug,
  questionEn: `Question ${slug}?`,
  answerEn: `Answer ${slug}.`,
  questionAr: "",
  answerAr: "",
  ...over,
});
const jsonLd = (out) =>
  [...out.matchAll(/<script type="application\/ld\+json">([^<]*)<\/script>/g)].map((m) =>
    JSON.parse(m[1]),
  );

test("FAQs render with a FAQPage JSON-LD that repeats exactly the visible text", () => {
  const out = page(h(mods.extras.LandingFaqs, { faqs: [faq("a"), faq("b")] }));
  assert.match(out, /data-testid="landing-faqs"/);
  assert.match(out, /Question a\?/);
  const docs = jsonLd(out);
  assert.equal(docs.length, 1);
  assert.equal(docs[0]["@type"], "FAQPage");
  assert.deepEqual(
    docs[0].mainEntity.map((q) => [q.name, q.acceptedAnswer.text]),
    [
      ["Question a?", "Answer a."],
      ["Question b?", "Answer b."],
    ],
  );
});

test("no FAQs, or FAQs without an answer, render nothing and emit no JSON-LD", () => {
  assert.equal(page(h(mods.extras.LandingFaqs, { faqs: [] })), "");
  assert.equal(page(h(mods.extras.LandingFaqs, { faqs: null })), "");
  assert.equal(page(h(mods.extras.LandingFaqs, { faqs: [faq("x", { answerEn: " " })] })), "");
});

test("FAQ text follows the language, with an English fallback per item", () => {
  const faqs = [faq("a", { questionAr: "سؤال؟", answerAr: "جواب." }), faq("b")];
  const ar = mods.extras.faqItemsFor(faqs, "ar");
  assert.deepEqual(
    ar.map((i) => i.q),
    ["سؤال؟", "Question b?"],
  );
  assert.deepEqual(
    mods.extras.faqItemsFor(faqs, "en").map((i) => i.q),
    ["Question a?", "Question b?"],
  );
});

test("a script-closing question cannot break out of the JSON-LD tag", () => {
  const out = page(
    h(mods.extras.LandingFaqs, { faqs: [faq("a", { questionEn: "</script><b>x" })] }),
  );
  assert.equal(jsonLd(out).length, 1);
  assert.ok(!/<\/script><b>/.test(out.split("application/ld+json")[1] ?? ""));
});

const stats = (over = {}) => ({
  available: true,
  cluster: "web-frontend",
  minSample: 10,
  rows: [
    { scope: "small", currency: "USD", sample: 12, p25: "100.00", p50: "200.00", p75: "300.00" },
  ],
  ...over,
});

test("price statistics show each row with its sample size and say they are not limited to the city", () => {
  const out = page(h(mods.extras.LandingPriceStats, { stats: stats(), city: "Cairo" }));
  assert.match(out, /data-testid="landing-price-stats"/);
  assert.match(out, /Small request/);
  assert.match(out, />12</);
  assert.match(out, /\$200/);
  assert.match(out, /not limited to <bdi>Cairo<\/bdi>/);
});

test("when the API has no row at the minimum sample, no figure shows", () => {
  const out = page(
    h(mods.extras.LandingPriceStats, {
      stats: stats({ available: false, rows: [] }),
      city: "Cairo",
    }),
  );
  assert.match(out, /Not enough accepted proposals yet/);
  assert.ok(!/<table/.test(out));
  assert.equal(page(h(mods.extras.LandingPriceStats, { stats: null, city: "Cairo" })), "");
});

test("the hire route mounts both blocks only when providers exist", async () => {
  const { readFileSync } = await import("node:fs");
  const src = readFileSync(`${root}src/routes/hire.$skill.$city.tsx`, "utf8");
  assert.match(src, /providers\.length > 0 \?[\s\S]*<LandingPriceStats[\s\S]*<LandingFaqs/);
});
