import assert from "node:assert/strict";
import { after, before, test } from "node:test";

import { SEED_SOURCE, cleanup, loadModule } from "./lib/render.mjs";

// Spec 06 task 12: the milestone timer and its action buttons (client side of a milestone), and
// the real-balances screen. Real components rendered with react-dom/server; the calls the buttons
// make are checked at the fetch boundary (no network).
const STUBS = { "@tanstack/react-router": new URL("./lib/stub-router.mjs", import.meta.url).pathname };

let m;
let sent;
before(async () => {
  m = await loadModule(
    SEED_SOURCE +
      `
    import { createElement } from "react";
    import { renderToStaticMarkup } from "react-dom/server";
    import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
    import { AutoReleaseTimer, ClientActions } from "@/features/workspace/milestones-tab";
    import { clientMilestoneActions } from "@/features/workspace/milestone-actions";
    import { wsFor } from "@/i18n/workspace";
    import { engagementService } from "@/services/engagement";
    import { paymentService } from "@/services";
    import { Route } from "@/routes/freelancer.earnings";
    import { I18nProvider } from "@/i18n/provider";
    import { usePreferencesStore } from "@/stores/preferences-store";
    export { clientMilestoneActions, engagementService, paymentService };

    const wrap = (qc, node) => createElement(QueryClientProvider, { client: qc },
      createElement(I18nProvider, null, node));

    export function actions(state, locale = "en") {
      seed(usePreferencesStore, { locale });
      const qc = new QueryClient();
      const ms = { id: "m1", name: "M", state, revisionsUsed: 0, revisionsIncluded: 2 };
      return renderToStaticMarkup(wrap(qc, createElement(ClientActions, { ms, w: wsFor(locale) })));
    }
    export function timer(at, now, locale = "en") {
      return renderToStaticMarkup(createElement(AutoReleaseTimer, { at, now, w: wsFor(locale) }));
    }
    export function earnings(data, locale = "en") {
      seed(usePreferencesStore, { locale });
      const qc = new QueryClient();
      if (data) qc.setQueryData(["freelancer", "earnings-summary"], data);
      return renderToStaticMarkup(wrap(qc, createElement(Route.options.component)));
    }
  `,
    { stubs: STUBS },
  );
  globalThis.window = { location: { origin: "https://site.test", pathname: "/", search: "" } };
  globalThis.fetch = async (url, init) => {
    sent = { url: String(url), method: init?.method, body: init?.body ? JSON.parse(init.body) : undefined };
    return new Response(JSON.stringify({ success: true, data: { released: true } }), { status: 200, headers: { "content-type": "application/json" } });
  };
});
after(() => {
  delete globalThis.window;
  cleanup();
});

test("button rules: accept and request changes only while submitted", () => {
  assert.deepEqual(m.clientMilestoneActions("submitted"), { accept: true, requestChanges: true, dispute: true, releaseWarranty: false });
  for (const s of ["funded", "in_progress", "revision_requested", "accepted", undefined]) {
    const a = m.clientMilestoneActions(s);
    assert.equal(a.accept, false, String(s));
    assert.equal(a.requestChanges, false, String(s));
  }
});

test("button rules: the early warranty release shows only after acceptance, a dispute never on a closed milestone", () => {
  assert.equal(m.clientMilestoneActions("accepted").releaseWarranty, true);
  assert.equal(m.clientMilestoneActions("submitted").releaseWarranty, false);
  for (const s of ["released", "refunded", "cancelled", "draft", undefined]) {
    assert.equal(m.clientMilestoneActions(s).dispute, false, String(s));
  }
});

test("a submitted milestone renders accept, request changes and dispute", () => {
  const html = m.actions("submitted");
  assert.ok(html.includes("Accept and release payment"));
  assert.ok(html.includes("Request changes"));
  assert.ok(html.includes("Open a dispute"));
  assert.ok(!html.includes("Release the warranty hold now"));
});

test("an accepted milestone renders the warranty release, not the accept button", () => {
  const html = m.actions("accepted");
  assert.ok(html.includes("Release the warranty hold now"));
  assert.ok(!html.includes("Accept and release payment"));
});

test("a funded milestone has no accept button; the client can still open a dispute", () => {
  const html = m.actions("funded");
  assert.ok(!html.includes("Accept and release payment") && !html.includes("Request changes"));
  assert.ok(html.includes("Open a dispute"));
});

test("Arabic buttons", () => {
  const html = m.actions("submitted", "ar");
  assert.ok(html.includes("قبول وصرف الدفعة") && html.includes("طلب تعديلات"));
  assert.ok(m.actions("accepted", "ar").includes("صرف مبلغ الضمان الآن"));
});

test("timer: days left, due, and nothing when there is no valid date", () => {
  const now = Date.parse("2026-12-15T00:00:00Z");
  assert.ok(m.timer("2026-12-18T00:00:00Z", now).includes("Days left: 3"));
  assert.ok(m.timer("2026-12-15T06:00:00Z", now).includes("Days left: 1"));
  assert.ok(m.timer("2026-12-14T00:00:00Z", now).includes("Auto-accept is due"));
  assert.equal(m.timer(null, now), "");
  assert.equal(m.timer("not a date", now), "");
  assert.ok(m.timer("2026-12-14T00:00:00Z", now, "ar").includes("حان موعد القبول التلقائي"));
});

test("the buttons call the real endpoints with the milestone id", async () => {
  await m.engagementService.acceptMilestone("m1");
  assert.match(sent.url, /\/engagement\/milestone-accept$/);
  assert.deepEqual(sent.body, { milestoneId: "m1" });
  await m.engagementService.requestChanges("m1", "fix the logo");
  assert.match(sent.url, /\/engagement\/milestones\/m1\/changes$/);
  assert.deepEqual(sent.body, { comments: "fix the logo" });
  await m.engagementService.releaseWarranty("m1");
  assert.match(sent.url, /\/finance\/milestones\/release-warranty$/);
  assert.equal(sent.method, "POST");
  assert.deepEqual(sent.body, { milestoneId: "m1" });
});

// --- real balances ----------------------------------------------------------------------------
const block = (over = {}) => ({
  currency: "EGP",
  available: 1200,
  held: 300,
  inTransit: 150,
  paidOut: 4000,
  inEscrow: 2500,
  fees: 450,
  earned: 8000,
  ...over,
});
const data = (over = {}) => ({
  currencies: [block()],
  years: [{ year: 2026, currency: "EGP", earned: 8000, fees: 450, gross: 8450, paidOut: 4000 }],
  taxNote: "Keep your invoices.",
  ...over,
});

test("balances: every bucket from the ledger is shown with its label", () => {
  const html = m.earnings(data());
  for (const label of ["Available", "In escrow", "Held until the warranty ends", "On its way to your bank", "Paid out", "Platform fees", "Earned in total"]) {
    assert.ok(html.includes(label), label);
  }
  for (const n of ["1,200", "2,500", "300", "150", "4,000", "450", "8,000"]) assert.ok(html.includes(n), n);
  assert.ok(html.includes("Balances · EGP"));
  assert.ok(html.includes("Year by year") && html.includes("2026"));
});

test("balances: one block per currency, never added together", () => {
  const html = m.earnings(data({ currencies: [block(), block({ currency: "USD", available: 77 })] }));
  assert.ok(html.includes("Balances · EGP") && html.includes("Balances · USD"));
});

test("balances: no ledger rows shows the empty text, not zeros", () => {
  const html = m.earnings(data({ currencies: [], years: [] }));
  assert.ok(html.includes("No earnings yet"));
  assert.ok(!html.includes("Available"));
});

test("balances: while loading there are no amounts", () => {
  const html = m.earnings(null);
  assert.ok(!html.includes("Earned in total") && !html.includes("No earnings yet"));
});

test("balances: Arabic labels", () => {
  const html = m.earnings(data(), "ar");
  assert.ok(/[\u0600-\u06FF]/.test(html));
  assert.ok(!html.includes("Earned in total"));
});
