/**
 * Code-splitting rules behind the Lighthouse budget (Spec 14 task 7, docs/lighthouse-plan.md).
 * Each rule keeps something heavy out of the main bundle. The numbers are in the plan; these tests
 * keep the structure from drifting back.
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

const read = (p) => readFileSync(new URL(`../${p}`, import.meta.url), "utf8");

test("the mock adapter loads on demand, so a real-API build ships no mock data", () => {
  const src = read("src/services/api-client.ts");
  assert.ok(!/^import .*mock-adapter/m.test(src), "no static import of the mock adapter");
  assert.match(src, /await import\("\.\/mocks\/mock-adapter"\)/);
  // The switch must read dotted import.meta.env names so the bundler can fold it.
  assert.match(src, /import\.meta\.env\.VITE_USE_REAL_API === "true"/);
  assert.ok(!/import\.meta\.env\?\./.test(src));
});

test("the command palette dialog (cmdk, nav maps, admin strings) loads on first use", () => {
  const shell = read("src/components/navigation/command-palette.tsx");
  assert.match(shell, /lazy\(\(\) =>\s*import\("\.\/command-palette-dialog"\)/);
  assert.match(shell, /event\.metaKey \|\| event\.ctrlKey/);
  assert.ok(!/from "@\/i18n\/admin"|from "@\/components\/ui\/command"/.test(shell));
  const dialog = read("src/components/navigation/command-palette-dialog.tsx");
  assert.match(dialog, /export function CommandPaletteDialog/);
});

test("route files keep zod out of the main bundle", () => {
  for (const f of ["search", "contact", "consultation"]) {
    assert.ok(!/from "zod"/.test(read(`src/routes/${f}.tsx`)), `${f} route imports zod`);
  }
  assert.match(read("src/features/marketing/form-schemas.ts"), /from "zod"/);
});

test("the search route still reads q and mode as strings with the same defaults", async () => {
  assert.match(read("src/routes/search.tsx"), /validateSearch: validateSearchParams/);
  const src = read("src/features/discovery/search-params.ts");
  assert.match(src, /typeof value === "string" \? value : fallback/);
  assert.match(src, /text\(search\["q"\], ""\)/);
  assert.match(src, /text\(search\["mode"\], "talent"\)/);
});

test("the page hero is visible in the server HTML (no hidden first state)", () => {
  // The hero is plain markup with no entrance animation (it used motion with initial={false}).
  const src = read("src/components/marketing/page-kit.tsx");
  const hero = src.slice(src.indexOf("export function PageHero"), src.indexOf("export interface FeatureItem"));
  assert.match(hero, /<h1\b/);
  assert.ok(!/motion|initial=|data-reveal|Reveal/.test(hero), "hero has no hidden first state");
});

test("the Lighthouse plan records measured numbers and says whether the CI job blocks", () => {
  const doc = read("docs/lighthouse-plan.md");
  assert.match(doc, /Before and after/);
  assert.match(doc, /OBSERVED/);
  const ci = read(".github/workflows/frontend-ci.yml");
  const blocking = !/Lighthouse CI\n\s+continue-on-error: true/.test(ci);
  assert.match(doc, blocking ? /blocks the pull request/ : /report only/i);
});
