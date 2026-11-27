import assert from "node:assert/strict";
import { test } from "node:test";

import { mockBuildGuardPlugin, mockBuildProblem } from "./mock-build-guard.mjs";

test("production without a real-API setting is refused", () => {
  assert.match(mockBuildProblem({ mode: "production", env: {} }), /mock adapter/);
  assert.ok(mockBuildProblem({ mode: "production", env: { VITE_USE_REAL_API: "false" } }));
  assert.ok(mockBuildProblem({ mode: "production", env: { VITE_API_URL: "" } }));
});

test("production with VITE_USE_REAL_API=true or VITE_API_URL passes", () => {
  assert.equal(mockBuildProblem({ mode: "production", env: { VITE_USE_REAL_API: "true" } }), null);
  assert.equal(mockBuildProblem({ mode: "production", env: { VITE_API_URL: "https://x.example" } }), null);
});

test("development mode is never blocked", () => {
  assert.equal(mockBuildProblem({ mode: "development", env: {} }), null);
});

test("plugin throws on production build, ignores serve and dev build", () => {
  const plugin = mockBuildGuardPlugin(() => ({}));
  assert.throws(() => plugin.config({}, { command: "build", mode: "production" }), /mock adapter/);
  assert.doesNotThrow(() => plugin.config({}, { command: "serve", mode: "production" }));
  assert.doesNotThrow(() => plugin.config({}, { command: "build", mode: "development" }));
});
