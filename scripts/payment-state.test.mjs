import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

const { paymentReturnView, autoReleaseDaysLeft } = await import("../src/features/engagement/payment-state.ts");

test("return page: no intent id shows the empty state, even with a status", () => {
  assert.equal(paymentReturnView(undefined, false, "succeeded"), "none");
});

test("return page: a failed status call is an error, never a paid state", () => {
  assert.equal(paymentReturnView("i1", true, "succeeded"), "error");
});

test("return page: each server state maps to one view", () => {
  assert.equal(paymentReturnView("i1", false, "succeeded"), "succeeded");
  assert.equal(paymentReturnView("i1", false, "failed"), "failed");
  assert.equal(paymentReturnView("i1", false, "refunded"), "failed");
  assert.equal(paymentReturnView("i1", false, "needs_review"), "review");
  assert.equal(paymentReturnView("i1", false, "processing"), "pending");
  assert.equal(paymentReturnView("i1", false, undefined), "pending");
});

test("return page never reads the provider query string", () => {
  const src = readFileSync(new URL("../src/features/engagement/payment-return.tsx", import.meta.url), "utf8");
  assert.ok(!/location\.search|useSearch|URLSearchParams/.test(src));
  assert.ok(src.includes("usePaymentStatus(intentId)"));
});

test("auto-release timer counts whole days up and flags due or bad dates", () => {
  const now = Date.parse("2026-12-15T00:00:00Z");
  assert.equal(autoReleaseDaysLeft("2026-12-18T00:00:00Z", now), 3);
  assert.equal(autoReleaseDaysLeft("2026-12-15T06:00:00Z", now), 1);
  assert.equal(autoReleaseDaysLeft("2026-12-14T00:00:00Z", now), -1);
  assert.ok(autoReleaseDaysLeft("2026-12-15T00:00:00Z", now) <= 0);
  assert.equal(autoReleaseDaysLeft("not a date", now), null);
  assert.equal(autoReleaseDaysLeft(null, now), null);
});

test("every checkout and timer string used by the pages exists in the phrase table in Arabic", () => {
  const phrases = readFileSync(new URL("../src/i18n/phrases.ts", import.meta.url), "utf8");
  for (const key of [
    "Payment received",
    "We are checking your payment",
    "Confirming your payment",
    "The payment did not go through",
    "Auto-approval is due. Accept or request changes now.",
    "Auto-approves if you do not respond:",
  ]) {
    assert.ok(phrases.includes(JSON.stringify(key)), `missing phrase: ${key}`);
  }
});
