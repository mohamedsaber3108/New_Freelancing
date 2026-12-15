import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { test } from "node:test";

import { OUTPUTS, buildMatrix } from "./route-matrix.mjs";

test("docs/route-matrix.md and src/navigation/route-status.ts are up to date (run: node scripts/route-matrix.mjs)", () => {
  for (const [file, text] of OUTPUTS()) assert.equal(readFileSync(file, "utf8"), text, `${file} is stale`);
});

test("every file in src/routes has a status and the status is one of the four classes", () => {
  const rows = buildMatrix();
  const files = readdirSync(new URL("../src/routes", import.meta.url)).filter((f) => f.endsWith(".tsx"));
  assert.equal(rows.length, files.length);
  for (const r of rows) assert.ok(["real", "partial", "mock", "hidden"].includes(r.status), r.file);
});

test("pages that only read the empty org-section shell are classified mock", () => {
  const row = buildMatrix().find((r) => r.path === "/client/talent");
  assert.equal(row?.status, "mock");
});
