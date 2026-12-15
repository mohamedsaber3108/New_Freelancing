import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

// Spec 03 task 7: the admin Engines screen. These are contract checks on the source (the page
// needs a browser to render): it polls every 15 s, it is routed, it shows the required columns,
// retry asks for a reason, and every text key it uses exists in English and Arabic.
const page = readFileSync(new URL("../src/features/admin/engines-page.tsx", import.meta.url), "utf8");
const route = readFileSync(new URL("../src/routes/admin.engines.tsx", import.meta.url), "utf8");
const admin = readFileSync(new URL("../src/i18n/admin.ts", import.meta.url), "utf8");

test("engines screen polls every 15 seconds on both queries", () => {
  assert.match(page, /const POLL_MS = 15_000;/);
  assert.equal((page.match(/refetchInterval: POLL_MS/g) ?? []).length, 2);
});

test("engines screen is routed at /admin/engines", () => {
  assert.match(route, /createFileRoute\("\/admin\/engines"\)/);
  assert.match(route, /component: AdminEnginesPage/);
});

test("engines table has last run, success rate, p95 and dead-letter columns, and a retry action", () => {
  for (const col of ["col.last", "col.success", "col.p95", "col.dead"]) {
    assert.ok(page.includes(`admin.engines.${col}`), col);
  }
  assert.match(page, /staffService\.retryEngineRun\(/);
  assert.match(page, /<ReasonDialog/);
});

test("every admin.engines.* text key used by the screen exists in English and Arabic", () => {
  const used = [...new Set([...page.matchAll(/"(admin\.engines\.[a-zA-Z0-9_.]+)"/g)].map((m) => m[1]))];
  assert.ok(used.length > 15, `found ${used.length} keys`);
  for (const key of used) {
    // `codeLabel(t, "admin.engines.queue", code)` builds "<prefix>.<code>" keys at run time.
    const count = admin.split(`"${key}"`).length - 1 || admin.split(`"${key}.`).length - 1;
    assert.ok(count >= 2, `${key} must be defined in en and ar (found ${count})`);
  }
});
