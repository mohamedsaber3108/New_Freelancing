import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

const { PUBLIC_SWEEP } = await import("../e2e/helpers/public-routes.ts");
const { SWEEP, SWEEP_EXCLUSIONS } = await import("../e2e/helpers/authenticated-routes.ts");

// Rows of docs/route-matrix.md: | `/path` | `src/routes/file.tsx` | status | reason |
const rows = [...readFileSync("docs/route-matrix.md", "utf8").matchAll(/^\| `([^`]+)` \| `[^`]+` \| (\w+) \|/gm)].map(
  (m) => ({ path: m[1], status: m[2] }),
);
const swept = [...PUBLIC_SWEEP, ...SWEEP.flatMap((s) => s.paths)];

// "/help_/$slug" is the URL "/help/:slug"; "/$id" matches one segment.
const urlPattern = (route) =>
  new RegExp(`^${route.replace(/_(?=\/|$)/g, "").replace(/\$[A-Za-z]+/g, "[^/]+")}$`);

test("every real or partial route in docs/route-matrix.md is in the axe sweep or excluded with a reason", () => {
  const wanted = rows.filter((r) => r.status === "real" || r.status === "partial");
  assert.ok(wanted.length > 150);
  for (const { path } of wanted) {
    if (path in SWEEP_EXCLUSIONS) {
      assert.ok(SWEEP_EXCLUSIONS[path].length > 10, `${path}: exclusion needs a reason`);
      continue;
    }
    const re = urlPattern(path);
    assert.ok(swept.some((p) => re.test(p)), `${path} is not in the axe sweep`);
  }
});

test("every path in the axe sweep matches a route in the matrix, and exclusions name real routes", () => {
  const patterns = rows.map((r) => urlPattern(r.path));
  for (const p of swept) assert.ok(patterns.some((re) => re.test(p)), `${p} matches no route`);
  for (const path of Object.keys(SWEEP_EXCLUSIONS)) {
    assert.ok(rows.some((r) => r.path === path), `${path} is not a route`);
  }
});

test("no path is listed twice for the same role", () => {
  for (const { role, paths } of SWEEP) assert.equal(new Set(paths).size, paths.length, role);
  assert.equal(new Set(PUBLIC_SWEEP).size, PUBLIC_SWEEP.length);
});
