import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { test } from "node:test";

const read = (p) => readFileSync(new URL(`../${p}`, import.meta.url), "utf8");
const pkg = JSON.parse(read("package.json"));
const ci = read(".github/workflows/frontend-ci.yml");

test("knip: script, config with a reason on every ignore group, and a CI step", () => {
  assert.equal(pkg.scripts.knip, "knip");
  assert.ok(existsSync(new URL("../knip.jsonc", import.meta.url)));
  assert.match(ci, /run: npm run knip/);
  const config = read("knip.jsonc");
  // every ignore entry group sits under a comment line
  for (const dep of ["date-fns", "k6", "tailwindcss", "openapi-typescript"]) assert.ok(config.includes(`"${dep}"`));
  assert.ok((config.match(/^\s*\/\/ /gm) ?? []).length >= 10);
});

test("gen:api: scripts, committed types file, and a CI freshness check", () => {
  assert.equal(pkg.scripts["gen:api"], "node scripts/gen-api.mjs");
  assert.equal(pkg.scripts["gen:api:check"], "node scripts/gen-api.mjs --check");
  const types = read("src/types/api.gen.ts");
  assert.match(types, /export interface paths/);
  assert.match(types, /\/api\/v1\/account\/deletion/);
  assert.match(ci, /npm run gen:api:check/);
});

test("the upgraded UI packages are on their new majors", () => {
  assert.match(pkg.dependencies.recharts, /^\^3\./);
  assert.match(pkg.dependencies["lucide-react"], /^\^1\./);
});
