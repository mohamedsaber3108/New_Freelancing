import assert from "node:assert/strict";
import { after, before, test } from "node:test";

import { SEED_SOURCE, cleanup, loadModule } from "./lib/render.mjs";

// Spec 05 task 10: the staff AI dashboard page, rendered for real (react-dom/server) with the
// query cache filled by the same shape /staff/ai/overview returns. No browser, no network.
let m;
before(async () => {
  m = await loadModule(SEED_SOURCE + `
    import { createElement } from "react";
    import { renderToStaticMarkup } from "react-dom/server";
    import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
    import { AdminAiPage } from "@/features/admin/ai-page";
    import { I18nProvider } from "@/i18n/provider";
    import { useAuthStore } from "@/stores/auth-store";
    import { usePreferencesStore } from "@/stores/preferences-store";

    export function render({ data, error, permissions, locale }) {
      seed(usePreferencesStore, { locale });
      seed(useAuthStore, {
        status: "authenticated",
        user: { id: "u1", name: "Staff", email: "s@x.test", role: "admin", permissions },
      });
      const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
      if (data) qc.setQueryData(["admin", "ai-overview"], data);
      return renderToStaticMarkup(
        createElement(QueryClientProvider, { client: qc },
          createElement(I18nProvider, null, createElement(AdminAiPage))),
      );
    }
  `);
});
after(cleanup);

const row = (over = {}) => ({
  calls: 10,
  cost_usd: "0.1234",
  tokens_in: 1000,
  tokens_out: 500,
  tokens_cached: 200,
  cache_hit_rate: 0.25,
  failure_rate: 0.1,
  budget_refusals: 2,
  ...over,
});

const overview = (over = {}) => ({
  days: 7,
  totals: row(),
  by_day: [{ ...row(), date: "2026-12-14" }],
  by_engine: [{ ...row({ calls: 6 }), engine: "dalel.chat" }],
  by_model: [{ ...row({ calls: 4, failure_rate: null }), model: "model-a" }],
  budgets: [{ scope: "global", period: "day", limit_usd: "5.00", spent_usd: "1.25", reserved_usd: "0.10" }],
  engines: [
    { engine: "dalel.chat", adapter: "gateway", model: "model-a", enabled: true, eval_threshold: 0.8 },
    { engine: "dalel.brief", adapter: "rules", model: "", enabled: false, eval_threshold: 0.9 },
  ],
  evals: [{ engine: "dalel.chat", cases: 12, arabic_cases: 5, baseline_score: 0.5, floor: null }],
  ...over,
});

const ok = { permissions: ["admin.access", "config.manage"] };

test("with data: totals, every table and the routing and quality sets are on the page", () => {
  const html = m.render({ data: overview(), locale: "en", ...ok });
  for (const id of [
    "admin-ai-totals",
    "admin-ai-by-day",
    "admin-ai-by-engine",
    "admin-ai-by-model",
    "admin-ai-budgets",
    "admin-ai-routing",
    "admin-ai-evals",
  ]) {
    assert.ok(html.includes(`data-testid="${id}"`), id);
  }
  assert.ok(html.includes("AI usage and cost"));
  assert.ok(html.includes("$0.1234"), "cost keeps 4 decimals");
  assert.ok(html.includes("25%") && html.includes("10%"), "rates are percentages");
  assert.ok(html.includes("2026-12-14") && html.includes("dalel.chat") && html.includes("model-a"));
  assert.ok(html.includes("Model on") && html.includes("Off: rule-based answer"));
  assert.ok(html.includes("80%") && html.includes("50%"), "quality-set score and model threshold are shown");
});

test("a missing rate is text, never 0%", () => {
  const html = m.render({ data: overview(), locale: "en", ...ok });
  assert.ok(html.includes("No calls"), "by_model row with failure_rate null says 'No calls'");
  const none = m.render({
    data: overview({ totals: row({ calls: 0, cache_hit_rate: null, failure_rate: null }) }),
    locale: "en",
    ...ok,
  });
  assert.ok(none.includes("No calls"));
  assert.ok(!/>0%</.test(none), "no invented 0%");
});

test("no calls and no engine switched on shows the empty state above the tables", () => {
  const html = m.render({
    data: overview({
      totals: row({ calls: 0, cost_usd: "0", cache_hit_rate: null, failure_rate: null, budget_refusals: 0 }),
      engines: [{ engine: "dalel.chat", adapter: "rules", model: "", enabled: false, eval_threshold: 0.8 }],
    }),
    locale: "en",
    ...ok,
  });
  assert.ok(html.includes("No AI calls yet"));
  assert.ok(html.includes('data-testid="admin-ai-routing"'));
});

test("before the first response the page shows the loading text, not numbers", () => {
  const html = m.render({ data: null, locale: "en", ...ok });
  assert.ok(html.includes("Loading AI usage"));
  assert.ok(!html.includes('data-testid="admin-ai-totals"'));
});

test("staff without the config permission see the forbidden state and no AI numbers", () => {
  const html = m.render({ data: overview(), locale: "en", permissions: ["admin.access"] });
  assert.ok(html.includes('data-testid="admin-section-forbidden"'));
  assert.ok(!html.includes("admin-ai-totals"));
  assert.ok(!html.includes("dalel.chat"));
});

test("Arabic: the page renders in Arabic with left-to-right ids inside", () => {
  const html = m.render({ data: overview(), locale: "ar", ...ok });
  assert.ok(html.includes("استخدام الذكاء الاصطناعي وتكلفته"));
  assert.ok(html.includes('<bdi dir="ltr">dalel.chat</bdi>'));
  assert.ok(!html.includes("AI usage and cost"));
});
