import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

// Needs a Node with type stripping (npm run test:unit passes --experimental-strip-types).
const cache = await import("../src/lib/ssr-cache.ts");

const req = (path, headers = {}) => new Request(`https://site.test${path}`, { headers });
const html = (status = 200) =>
  new Response("<html></html>", { status, headers: { "content-type": "text/html" } });
const nginx = readFileSync(new URL("../deploy/nginx.conf", import.meta.url), "utf8");

test("an anonymous public page gets shared-cache headers and Vary on the session", () => {
  const out = cache.withSsrCache(req("/pricing"), html());
  assert.equal(out.headers.get("cache-control"), cache.PUBLIC_CACHE_CONTROL);
  assert.match(out.headers.get("cache-control"), /s-maxage=\d+/);
  assert.match(out.headers.get("vary"), /Cookie/);
  assert.match(out.headers.get("vary"), /Authorization/);
});

test("a request with a session cookie or Authorization header is private and never s-maxage", () => {
  for (const headers of [{ cookie: "refresh=abc" }, { authorization: "Bearer t" }]) {
    const out = cache.withSsrCache(req("/pricing", headers), html());
    assert.equal(out.headers.get("cache-control"), "private, no-store");
    assert.doesNotMatch(out.headers.get("cache-control"), /public|s-maxage/);
  }
});

test("a personalised path is private even for an anonymous request", () => {
  for (const path of ["/messages", "/admin", "/settings/profile"]) {
    assert.equal(cache.withSsrCache(req(path), html()).headers.get("cache-control"), "private, no-store");
  }
});

test("a header set earlier on the response (Vary: Accept-Encoding) is kept next to ours", () => {
  const res = html();
  res.headers.set("vary", "Accept-Encoding");
  const vary = cache.withSsrCache(req("/pricing"), res).headers.get("vary");
  assert.match(vary, /Accept-Encoding/);
  assert.match(vary, /Cookie/);
});

test("nginx serves hashed /assets/ for a year as immutable, with the security headers repeated", () => {
  const block = nginx.match(/location \^~ \/assets\/ \{[\s\S]*?\n    \}/);
  assert.ok(block, "no /assets/ location in deploy/nginx.conf");
  assert.match(block[0], /Cache-Control "public, max-age=31536000, immutable"/);
  assert.match(block[0], /Vary "Accept-Encoding"/);
  assert.match(block[0], /proxy_hide_header Cache-Control/);
  assert.match(block[0], /X-Content-Type-Options/);
});

test("nginx does not override Cache-Control for the HTML location", () => {
  const block = nginx.match(/location \/ \{\n        proxy_pass http:\/\/usam_frontend;[\s\S]*?\n    \}/);
  assert.ok(block);
  assert.doesNotMatch(block[0], /Cache-Control/i);
});
