import assert from "node:assert/strict";
import { test } from "node:test";

// Needs a Node with type stripping (22.6+ with --experimental-strip-types, or 23.6+).
const { createQueryClient, shouldRetryQuery, queryRetryDelay } = await import("../src/lib/query-client.ts");

test("GET queries retry twice, with exponential backoff", () => {
  assert.equal(shouldRetryQuery(0, new Error("network")), true);
  assert.equal(shouldRetryQuery(1, { status: 503 }), true);
  assert.equal(shouldRetryQuery(2, { status: 503 }), false);
  assert.deepEqual([0, 1, 2, 5].map(queryRetryDelay), [1000, 2000, 4000, 8000]);
});

test("a 4xx answer is not retried", () => {
  for (const status of [400, 401, 403, 404, 409, 422, 429]) assert.equal(shouldRetryQuery(0, { status }), false, String(status));
});

test("mutations never retry and the client carries the query defaults", () => {
  const defaults = createQueryClient().getDefaultOptions();
  assert.equal(defaults.mutations?.retry, false);
  assert.equal(defaults.queries?.retry, shouldRetryQuery);
  assert.equal(defaults.queries?.retryDelay, queryRetryDelay);
});
