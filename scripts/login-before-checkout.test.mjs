import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { after, before, beforeEach, test } from "node:test";

import { SEED_SOURCE, cleanup, loadModule } from "./lib/render.mjs";

// Spec 01 task 7.1: contract, checkout and funding need a signed-in user. The hook sends a
// logged-out user to /login?redirect=<this page>, and the three pages ask it before they send a request.
const src = (p) => readFileSync(new URL(`../src/${p}`, import.meta.url), "utf8");

let m;
const calls = [];
before(async () => {
  m = await loadModule(
    SEED_SOURCE +
      `
    import { createElement } from "react";
    import { renderToStaticMarkup } from "react-dom/server";
    import { useRequireLogin } from "@/hooks/use-require-login";
    import { useAuthStore } from "@/stores/auth-store";
    import { sanitizeRedirect } from "@/lib/safe-redirect";
    export { sanitizeRedirect };

    export function ask(status, location) {
      seed(useAuthStore, { status });
      globalThis.window = { location };
      let result;
      function Probe() { result = useRequireLogin()(); return null; }
      renderToStaticMarkup(createElement(Probe));
      return result;
    }
  `,
    { stubs: { "@tanstack/react-router": new URL("./lib/stub-router.mjs", import.meta.url).pathname } },
  );
  globalThis.__router = { navigate: (opts) => calls.push(opts) };
});
beforeEach(() => {
  calls.length = 0;
});
after(() => {
  delete globalThis.window;
  delete globalThis.__router;
  cleanup();
});

test("a signed-in user goes on and nothing is redirected", () => {
  assert.equal(m.ask("authenticated", { pathname: "/checkout", search: "" }), true);
  assert.equal(calls.length, 0);
});

test("a logged-out user is sent to /login with this page as the redirect, and the caller must stop", () => {
  const ok = m.ask("unauthenticated", { pathname: "/discover/contract", search: "" });
  assert.equal(ok, false);
  assert.deepEqual(calls, [{ href: "/login?redirect=%2Fdiscover%2Fcontract" }]);
});

test("the query string of the page is kept in the redirect", () => {
  m.ask("unauthenticated", { pathname: "/checkout", search: "?plan=pro&x=a b" });
  assert.equal(calls[0].href, `/login?redirect=${encodeURIComponent("/checkout?plan=pro&x=a b")}`);
});

test("an expired or still-loading session is not treated as signed in", () => {
  assert.equal(m.ask("expired", { pathname: "/checkout", search: "" }), false);
  assert.equal(m.ask("loading", { pathname: "/checkout", search: "" }), false);
  assert.equal(calls.length, 2);
});

test("login accepts the redirect the hook builds, and still rejects an outside address", () => {
  m.ask("unauthenticated", { pathname: "/checkout", search: "?a=1" });
  const back = decodeURIComponent(new URL(calls[0].href, "https://site.test").searchParams.get("redirect"));
  assert.equal(m.sanitizeRedirect(back), "/checkout?a=1");
  assert.equal(m.sanitizeRedirect("https://evil.test/x"), null);
  assert.equal(m.sanitizeRedirect("//evil.test"), null);
});

// Each page calls the hook before the request it guards (the order matters: the guard first).
const guarded = [
  ["src/features/engagement/deal.tsx", "const acceptTerms = () => {", "setQuote("],
  ["src/features/engagement/contract-checkout.tsx", "const proceed = () => {", "createCheckout.mutate("],
  ["src/features/engagement/contract-checkout.tsx", "const submit = () => {", "fund.mutate("],
];
for (const [file, head, request] of guarded) {
  test(`${file.split("/").pop()}: ${head.split(" ")[1]} asks requireLogin() before ${request}`, () => {
    const text = src(file.replace("src/", ""));
    const start = text.indexOf(head);
    assert.ok(start >= 0, `${head} exists`);
    const body = text.slice(start, start + 400);
    const guard = body.indexOf("if (!requireLogin()) return;");
    const send = body.indexOf(request);
    assert.ok(guard >= 0, "guard present");
    assert.ok(send > guard, "guard comes before the request");
  });
}

test("the contract, checkout and fund screens are the pages that import the hook", () => {
  for (const f of ["features/engagement/contract-checkout.tsx", "features/engagement/deal.tsx"]) {
    assert.match(src(f), /import \{ useRequireLogin \} from "@\/hooks\/use-require-login";/);
  }
});
