import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

// Needs a Node with type stripping (22.6+ with --experimental-strip-types, or 23.6+).
const { sentryConfig, initSentry, captureRouteError } = await import("../src/lib/sentry.ts");

const read = (p) => readFileSync(new URL(`../${p}`, import.meta.url), "utf8");

test("no DSN: no config, init is skipped, capture does nothing", async () => {
  assert.equal(sentryConfig(undefined), null);
  assert.equal(sentryConfig({}), null);
  assert.equal(sentryConfig({ VITE_SENTRY_DSN: "   " }), null);
  assert.equal(await initSentry({}), false);
  assert.doesNotThrow(() => captureRouteError(new Error("x")));
});

test("with a DSN: release is the git sha, no personal data, no tracing", () => {
  const config = sentryConfig({ VITE_SENTRY_DSN: "https://k@o0.example.test/1", VITE_GIT_SHA: "abc123", MODE: "production" });
  assert.deepEqual(config, {
    dsn: "https://k@o0.example.test/1",
    release: "abc123",
    environment: "production",
    sendDefaultPii: false,
    tracesSampleRate: 0,
  });
  assert.equal(sentryConfig({ VITE_SENTRY_DSN: "https://k@o0.example.test/1" }).release, "unknown");
});

test("init outside a browser is skipped even with a DSN", async () => {
  assert.equal(await initSentry({ VITE_SENTRY_DSN: "https://k@o0.example.test/1" }), false);
});

test("the SDK is loaded lazily, the route error boundary captures, the router starts it", () => {
  assert.match(read("src/lib/sentry.ts"), /import\("@sentry\/react"\)/);
  assert.doesNotMatch(read("src/lib/sentry.ts"), /^import .* from "@sentry\/react"/m);
  assert.match(read("src/components/states/route-error.tsx"), /captureRouteError\(error/);
  assert.match(read("src/router.tsx"), /initSentry\(\)/);
  assert.match(read("vite.config.ts"), /VITE_GIT_SHA/);
});
