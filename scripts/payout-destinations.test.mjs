import assert from "node:assert/strict";
import { after, before, test } from "node:test";

import { SEED_SOURCE, cleanup, loadModule } from "./lib/render.mjs";

// Spec 06 task 7: payout accounts screen for freelancers. List, add, switch after the hold, with a
// password step-up on add and switch. Real component (react-dom/server) and the real transport
// with a fake fetch, so the step-up retry is exercised for real.
const STUBS = { "@tanstack/react-router": new URL("./lib/stub-router.mjs", import.meta.url).pathname };
const logic = await import("../src/features/freelancer/payout-destinations-logic.ts");

const NOW = Date.parse("2026-12-15T12:00:00Z");
const row = (over = {}) => ({
  id: "d1",
  kind: "bank",
  label: "Main",
  mask: "•••• 4321",
  active: true,
  verified: false,
  cooldownUntil: null,
  ...over,
});

// ── pure rules ────────────────────────────────────────────────────────────────────────────────
test("status: active, held, ready to switch, or inactive", () => {
  assert.equal(logic.destinationStatus(row(), NOW), "active");
  assert.equal(logic.destinationStatus(row({ active: false, cooldownUntil: "2026-12-16T12:00:00Z" }), NOW), "waiting");
  assert.equal(logic.destinationStatus(row({ active: false, cooldownUntil: "2026-12-15T11:00:00Z" }), NOW), "ready");
  assert.equal(logic.destinationStatus(row({ active: false, cooldownUntil: null }), NOW), "inactive");
  assert.equal(logic.destinationStatus(row({ active: false, cooldownUntil: "nope" }), NOW), "inactive");
});

test("hold hours are read from the server time, rounded up, never negative", () => {
  assert.equal(logic.holdHoursLeft("2026-12-17T12:00:00Z", NOW), 48);
  assert.equal(logic.holdHoursLeft("2026-12-15T12:30:00Z", NOW), 1);
  assert.equal(logic.holdHoursLeft("2026-12-15T11:00:00Z", NOW), 0);
  assert.equal(logic.holdHoursLeft(null, NOW), 0);
  assert.equal(logic.holdHoursLeft("bad", NOW), 0);
});

test("validation: kind must be bank or wallet and the number needs 6 to 255 characters", () => {
  const ok = { kind: "bank", reference: "EG12 3456 7890", label: "" };
  assert.deepEqual(logic.validateDestination(ok), []);
  assert.deepEqual(logic.validateDestination({ ...ok, kind: "cash" }), ["kind"]);
  assert.deepEqual(logic.validateDestination({ ...ok, reference: "  123  " }), ["reference"]);
  assert.deepEqual(logic.validateDestination({ ...ok, reference: "x".repeat(256) }), ["reference"]);
});

test("the request keeps the number out of the mask: only the last four characters are masked in", () => {
  const body = logic.addBody({ kind: "wallet", reference: " 0100 123 4567 ", label: "  Phone  " });
  assert.deepEqual(body, { kind: "wallet", reference: "0100 123 4567", mask: "•••• 4567", label: "Phone" });
  assert.ok(!body.mask.includes("0100"));
});

// ── rendered screen and calls ─────────────────────────────────────────────────────────────────
let m;
const calls = [];
before(async () => {
  m = await loadModule(
    SEED_SOURCE +
      `
    import { createElement } from "react";
    import { renderToStaticMarkup } from "react-dom/server";
    import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
    import { PayoutDestinationsView } from "@/features/freelancer/payout-destinations";
    import { I18nProvider } from "@/i18n/provider";
    import { usePreferencesStore } from "@/stores/preferences-store";
    import { paymentService } from "@/services";
    import { addBody } from "@/features/freelancer/payout-destinations-logic";
    import { registerStepUpPrompt } from "@/services/step-up";
    import { useAuthStore } from "@/stores/auth-store";
    export { paymentService, addBody, registerStepUpPrompt, useAuthStore };

    export function screen(data, now, locale = "en") {
      seed(usePreferencesStore, { locale });
      const qc = new QueryClient();
      if (data) qc.setQueryData(["finance", "payout-destinations"], { results: data });
      return renderToStaticMarkup(createElement(QueryClientProvider, { client: qc },
        createElement(I18nProvider, null, createElement(PayoutDestinationsView, { now }))));
    }
  `,
    { stubs: STUBS },
  );
  globalThis.window = { location: { origin: "https://site.test", pathname: "/", search: "" } };
  let stepUpAsked = 0;
  globalThis.__stepUpAsked = () => stepUpAsked;
  m.registerStepUpPrompt(async (submit) => {
    stepUpAsked += 1;
    return submit("my-password");
  });
  const json = (status, body) =>
    new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
  globalThis.fetch = async (url, init = {}) => {
    const headers = init.headers ?? {};
    const call = { url: new URL(String(url)).pathname, method: init.method ?? "GET", headers, body: init.body ? JSON.parse(init.body) : undefined };
    calls.push(call);
    if (call.url.endsWith("/auth/step-up")) return json(200, { success: true, data: { stepUpToken: "tok-1" } });
    const needsStepUp = call.method === "POST" && call.url.includes("payout-destinations");
    if (needsStepUp && !Object.keys(headers).some((h) => h.toLowerCase() === "x-step-up-token")) {
      return json(403, { success: false, code: "STEP_UP_REQUIRED", message: "Confirm your password" });
    }
    if (call.url.endsWith("/confirm")) return json(200, { success: true, data: { confirmed: true } });
    if (call.method === "POST") return json(201, { success: true, data: row({ active: false, cooldownUntil: "2026-12-17T12:00:00Z" }) });
    return json(200, { success: true, data: { results: [row()] } });
  };
});
after(() => {
  delete globalThis.window;
  cleanup();
});

test("list: the active account, a held account with its end time, and one ready to switch", () => {
  const html = m.screen(
    [
      row(),
      row({ id: "d2", kind: "wallet", label: "Phone", mask: "•••• 9999", active: false, cooldownUntil: "2026-12-17T12:00:00Z" }),
      row({ id: "d3", mask: "•••• 1111", active: false, cooldownUntil: "2026-12-15T10:00:00Z" }),
    ],
    NOW,
  );
  assert.ok(html.includes("•••• 4321") && html.includes("In use"));
  assert.ok(html.includes("Mobile wallet") && html.includes("On hold") && html.includes("48</bdi> hours left"));
  assert.ok(html.includes("Switch payouts to this account"));
  assert.equal(html.split("Switch payouts to this account").length - 1, 1, "only the ready one has the button");
  assert.ok(html.includes("Add a payout account"));
});

test("list: no number is ever shown, only the mask the server sends", () => {
  const html = m.screen([row({ reference: "EG-SECRET-123456", provider_token: "TOKEN-XYZ" })], NOW);
  assert.ok(!html.includes("SECRET") && !html.includes("TOKEN-XYZ"));
  assert.ok(html.includes("•••• 4321"));
});

test("empty list says so and still offers the add form", () => {
  const html = m.screen([], NOW);
  assert.ok(html.includes("No payout account yet"));
  assert.ok(html.includes('id="payout-reference"'));
});

test("before the list arrives: loading text, no empty message", () => {
  const html = m.screen(null, NOW);
  assert.ok(html.includes("Loading your payout accounts"));
  assert.ok(!html.includes("No payout account yet"));
});

test("Arabic", () => {
  const html = m.screen([row({ active: false, cooldownUntil: "2026-12-17T12:00:00Z" })], NOW, "ar");
  assert.ok(html.includes("حسابات استلام الأرباح") && html.includes("قيد الحجز") && html.includes("ساعة متبقية"));
  assert.ok(html.includes("إضافة حساب لاستلام الأرباح"));
  assert.ok(!html.includes("Payout accounts"));
});

test("adding: the first try is refused for step-up, the password is asked once, and the retry carries the proof", async () => {
  calls.length = 0;
  await m.paymentService.addPayoutDestination(m.addBody({ kind: "bank", reference: "EG123456789", label: "Main" }));
  assert.equal(globalThis.__stepUpAsked(), 1);
  const posts = calls.filter((c) => c.url.endsWith("/finance/payout-destinations") && c.method === "POST");
  assert.equal(posts.length, 2);
  assert.deepEqual(posts[1].body, { kind: "bank", reference: "EG123456789", mask: "•••• 6789", label: "Main" });
  const header = Object.entries(posts[1].headers).find(([k]) => k.toLowerCase() === "x-step-up-token");
  assert.equal(header?.[1], "tok-1");
  assert.ok(calls.some((c) => c.url.endsWith("/auth/step-up") && c.body?.password === "my-password"));
});

test("switching: confirm goes to the destination's own endpoint with a step-up", async () => {
  calls.length = 0;
  const res = await m.paymentService.confirmPayoutDestination("d9");
  assert.deepEqual(res, { confirmed: true });
  const posts = calls.filter((c) => c.url.endsWith("/finance/payout-destinations/d9/confirm"));
  assert.equal(posts.length, 2);
  assert.ok(Object.keys(posts[1].headers).some((k) => k.toLowerCase() === "x-step-up-token"));
});

test("listing asks no password", async () => {
  calls.length = 0;
  const res = await m.paymentService.payoutDestinations();
  assert.equal(res.results.length, 1);
  assert.equal(calls.length, 1);
});

test("the screen is on the earnings page, hidden in the demo build, and outside the balances", async () => {
  const { readFileSync } = await import("node:fs");
  const page = readFileSync(new URL("../src/routes/freelancer.earnings.tsx", import.meta.url), "utf8");
  assert.ok(page.includes("<PayoutDestinationsView />"));
  assert.ok(/IS_MOCK_TRANSPORT \? null/.test(page));
  assert.ok(page.indexOf("</AsyncState>") < page.indexOf("<PayoutDestinationsView />"));
});
