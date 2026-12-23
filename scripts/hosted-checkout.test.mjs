import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

const { isTrustedCheckoutScript, hasHostedCheckout, isMpgsCheckout } = await import(
  "../src/features/engagement/hosted-checkout.ts"
);

const GOOD = "https://gateway.example.invalid/static/checkout/checkout.min.js";

test("only an https checkout.min.js address is run as a script", () => {
  assert.ok(isTrustedCheckoutScript(GOOD));
  assert.ok(!isTrustedCheckoutScript(undefined));
  assert.ok(!isTrustedCheckoutScript(""));
  assert.ok(!isTrustedCheckoutScript("http://gateway.example.invalid/static/checkout/checkout.min.js"));
  assert.ok(!isTrustedCheckoutScript("https://gateway.example.invalid/other.js"));
  assert.ok(!isTrustedCheckoutScript("https://u:p@gateway.example.invalid/static/checkout/checkout.min.js"));
  assert.ok(!isTrustedCheckoutScript("javascript:alert(1)"));
  assert.ok(!isTrustedCheckoutScript("not a url"));
});

test("an MPGS checkout needs a session, any other needs a redirect address", () => {
  assert.ok(isMpgsCheckout({ provider: "mpgs", url: "" }));
  assert.ok(hasHostedCheckout({ provider: "mpgs", url: "", sessionId: "S1", scriptUrl: GOOD }));
  assert.ok(!hasHostedCheckout({ provider: "mpgs", url: "" }));
  assert.ok(hasHostedCheckout({ provider: "paymob", url: "https://pay.example.invalid/x" }));
  assert.ok(!hasHostedCheckout({ provider: "paymob", url: "" }));
  assert.ok(!hasHostedCheckout(null));
  assert.ok(!hasHostedCheckout(undefined));
});

test("the hosted page is opened with configure then showPaymentPage", () => {
  const src = readFileSync(
    new URL("../src/features/engagement/hosted-checkout.ts", import.meta.url),
    "utf8",
  );
  assert.ok(src.indexOf("api.configure({ session: { id: checkout.sessionId } })") > 0);
  assert.ok(src.indexOf("api.configure") < src.indexOf("api.showPaymentPage()"));
});

test("the return page hands the indicator to the server and shows only the server status", () => {
  const page = readFileSync(
    new URL("../src/features/engagement/payment-return.tsx", import.meta.url),
    "utf8",
  );
  assert.ok(page.includes("confirm.mutate({ intentId, resultIndicator })"));
  assert.ok(!/location\.search|useSearch|URLSearchParams/.test(page));
  const route = readFileSync(new URL("../src/routes/checkout.return.tsx", import.meta.url), "utf8");
  assert.ok(route.includes('search["resultIndicator"]'));
});
