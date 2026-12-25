// Spec 14 task 7, second round: the changes that brought the five Lighthouse routes under the
// LCP, CLS and script-size budgets (docs/lighthouse-plan.md). Each test pins one rule so it does
// not drift back. Needs a Node with type stripping (22.6+ with --experimental-strip-types).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";

const read = (p) => readFileSync(new URL(`../${p}`, import.meta.url), "utf8");
const code = (p) => read(p).replace(/\/\*[\s\S]*?\*\//g, "").replace(/^\s*\/\/.*$/gm, "");

// Files every public page loads. None may import the motion library.
const PUBLIC_MODULES = [
  "src/components/marketing/page-kit.tsx",
  "src/components/marketplace/cards.tsx",
  "src/features/discovery/discovery-page.tsx",
  "src/features/discovery/result-card.tsx",
  "src/routes/index.tsx",
  "src/routes/pricing.tsx",
  "src/routes/categories.tsx",
  "src/routes/explore.tsx",
  "src/routes/blog.index.tsx",
  "src/routes/case-studies.tsx",
  "src/components/motion/reveal.tsx",
];

test("public pages animate with CSS, not the motion library", () => {
  for (const f of PUBLIC_MODULES) {
    assert.ok(!/from "motion\/react"|from "@\/components\/motion\/motion-kit"/.test(code(f)), f);
  }
  const css = read("src/styles.css");
  assert.match(css, /@keyframes reveal-rise/);
  assert.match(css, /\[data-reveal="hidden"\] > \*/);
  assert.match(css, /\.reveal-in > \*/);
  const reveal = read("src/components/motion/reveal.tsx");
  // Hidden only after hydration, only below the fold, never with reduced motion.
  assert.match(reveal, /prefers-reduced-motion: reduce/);
  assert.match(reveal, /getBoundingClientRect\(\)\.top < window\.innerHeight\) return/);
  assert.match(reveal, /dataset\["reveal"\] = "hidden"/);
});

test("the Arabic dictionary loads only for Arabic", () => {
  const locale = code("src/i18n/locale.ts");
  for (const file of ["src/i18n/locale.ts", "src/i18n/provider.tsx", "src/routes/__root.tsx", "src/router.tsx"]) {
    assert.ok(!/^import (?!type).*phrases(-app)?"/m.test(code(file)), `${file} has no static import of a dictionary`);
  }
  assert.match(locale, /import\("\.\/phrases"\)/);
  assert.match(locale, /import\("\.\/phrases-app"\)/);
  assert.match(code("src/routes/__root.tsx"), /=== "ar"[^;]*loadArabic\(/);
});

test("sonner loads with the first screen that can toast", async () => {
  const src = (p) => code(p);
  const { execSync } = await import("node:child_process");
  const users = execSync('grep -rl "from \\"sonner\\"" src', { encoding: "utf8" }).trim().split("\n").sort();
  assert.deepEqual(users, ["src/components/ui/sonner.tsx", "src/lib/toast.ts"]);
  assert.match(src("src/app/providers.tsx"), /lazy\(\(\) =>\s*import\("@\/components\/ui\/sonner"\)/);
  assert.match(src("src/lib/toast.ts"), /requestToaster\(\);/);
  const signal = await import("../src/components/ui/toaster-signal.ts");
  assert.doesNotThrow(() => signal.requestToaster());
});

test("dialogs, menus and popovers of the shell load on first use", () => {
  const lazyOf = (file, target) =>
    assert.match(code(file), new RegExp(`lazy\\(\\(\\) =>\\s*import\\("${target.replace(/[./]/g, "\\$&")}"\\)`), `${file} -> ${target}`);
  lazyOf("src/components/navigation/toggles.tsx", "./theme-menu");
  lazyOf("src/components/dalel/quick-assistant.tsx", "./quick-assistant-popover");
  lazyOf("src/components/marketing/navbar.tsx", "@/components/marketing/mobile-menu");
  lazyOf("src/components/marketing/navbar.tsx", "@/components/navigation/controls");
  lazyOf("src/components/consent/cookie-consent.tsx", "./cookie-preferences-dialog");
  lazyOf("src/features/auth/step-up-dialog.tsx", "./step-up-form");
  lazyOf("src/app/providers.tsx", "@/components/consent/policy-reacceptance");
  lazyOf("src/components/ui/lazy-tooltip.tsx", "./lazy-tooltip-impl");
  lazyOf("src/features/discovery/discovery-page.tsx", "./filter-panel");
  lazyOf("src/features/discovery/discovery-page.tsx", "./compare-tray");
  // No Radix dialog, popover, dropdown or tooltip is imported statically by these files.
  for (const f of [
    "src/app/providers.tsx",
    "src/components/marketing/navbar.tsx",
    "src/components/marketing/footer.tsx",
    "src/components/navigation/toggles.tsx",
    "src/components/dalel/quick-assistant.tsx",
    "src/components/consent/cookie-consent.tsx",
    "src/features/auth/step-up-dialog.tsx",
    "src/design-system/primitives.tsx",
    "src/features/discovery/search-bar.tsx",
  ]) {
    assert.ok(
      !/from "@\/components\/ui\/(dialog|popover|dropdown-menu|tooltip|select|sheet|accordion)"/.test(code(f)),
      f,
    );
  }
  // The footer currency and the discovery sort are native selects with a label.
  assert.match(read("src/components/marketing/footer.tsx"), /<select\s+defaultValue="EGP"\s+aria-label=\{tr\("Currency"\)\}/);
  assert.match(read("src/features/discovery/search-bar.tsx"), /aria-label=\{tr\("Sort results"\)\}/);
});

test("the public navbar does not pull the role menus", () => {
  assert.match(code("src/components/marketing/navbar.tsx"), /from "@\/navigation\/role-home"/);
  assert.ok(!/from "@\/navigation\/nav-config"/.test(code("src/components/marketing/navbar.tsx")));
  assert.match(read("src/navigation/nav-config.ts"), /export \{ roleHome \} from "\.\/role-home"/);
  // The discovery filters do not import the mock dataset.
  assert.ok(!/mocks\/mock-discovery/.test(code("src/features/discovery/filter-config.ts")));
  // The legal texts are not in the marketing content module.
  assert.ok(!/legalDocuments/.test(read("src/features/marketing/content.ts")));
});

test("built assets are pre-compressed and grouped into few files", () => {
  const config = read("vite.config.ts");
  assert.match(config, /compressPublicAssets: \{ gzip: true, brotli: true \}/);
  assert.match(config, /\{ name: "framework", test: FRAMEWORK, priority: 2 \}/);
  assert.match(config, /name: "icons", test: \/node_modules\[\\\\\/\]lucide-react\[\\\\\/\]\/, minShareCount: 10/);
  assert.match(config, /codeSplitting: clientChunks/);
});

test("web fonts do not shift the page: metric fallbacks and preloads", () => {
  const css = read("src/styles.css");
  for (const face of ["Inter Tight Fallback", "Inter Tight Fallback DejaVu"]) {
    const block = css.slice(css.indexOf(`font-family: "${face}";`));
    assert.match(block.slice(0, 400), /size-adjust: [\d.]+%;/, face);
    assert.match(block.slice(0, 400), /ascent-override: [\d.]+%;/, face);
  }
  assert.match(css, /--font-latin: "Inter Tight", "Inter Tight Fallback", "Inter Tight Fallback DejaVu"/);
  const root = read("src/routes/__root.tsx");
  assert.match(root, /rel: "preload", href: interTight400, as: "font", type: "font\/woff2", crossOrigin: "anonymous"/);
  assert.match(root, /inter-tight-latin-400-normal\.woff2\?url/);
});

test("the cookie banner is server-rendered and hidden early when a decision is stored", async () => {
  const { consentDecidedScript, CONSENT_STORAGE_KEY } = await import("../src/lib/consent/consent-decided-script.ts");
  const store = read("src/lib/consent/consent-store.ts");
  const CONSENT_VERSION = /export const CONSENT_VERSION = "([^"]+)"/.exec(store)[1];
  assert.match(store, new RegExp(`name: "${CONSENT_STORAGE_KEY}"`));
  const run = (stored) => {
    const attrs = {};
    const ctx = {
      localStorage: { getItem: (k) => (k === CONSENT_STORAGE_KEY ? stored : null) },
      document: { documentElement: { setAttribute: (k, v) => (attrs[k] = v) } },
    };
    vm.runInNewContext(consentDecidedScript(CONSENT_VERSION), ctx);
    return "data-cookie-decided" in attrs;
  };
  const state = (s) => JSON.stringify({ state: s, version: 0 });
  assert.equal(run(state({ decidedAt: "2026-12-01T00:00:00Z", version: CONSENT_VERSION })), true);
  assert.equal(run(state({ decidedAt: "2026-12-01T00:00:00Z", version: "2020.01.01" })), false, "stale version");
  assert.equal(run(state({ decidedAt: null, version: CONSENT_VERSION })), false, "never decided");
  assert.equal(run(null), false, "nothing stored");
  assert.equal(run("{not json"), false, "bad JSON");
  // Storage that throws (blocked cookies) leaves the banner visible.
  const attrs = {};
  vm.runInNewContext(consentDecidedScript(CONSENT_VERSION), {
    localStorage: { getItem: () => { throw new Error("blocked"); } },
    document: { documentElement: { setAttribute: (k, v) => (attrs[k] = v) } },
  });
  assert.deepEqual(attrs, {});

  const banner = read("src/components/consent/cookie-consent.tsx");
  assert.match(banner, /\{!mounted \|\| needsDecision \? \(/);
  assert.match(banner, /data-cookie-banner=\{mounted \? undefined : "ssr"\}/);
  assert.match(read("src/styles.css"), /html\[data-cookie-decided\] \[data-cookie-banner="ssr"\] \{\s*display: none;/);
  assert.match(read("src/routes/__root.tsx"), /\{ children: consentDecidedScript\(CONSENT_VERSION\) \}/);
});

test("the Lighthouse job blocks and its budgets are the spec's", () => {
  const ci = read(".github/workflows/frontend-ci.yml");
  const job = ci.slice(ci.indexOf("  lighthouse:"), ci.indexOf("  compose-secrets:"));
  assert.ok(!/continue-on-error/.test(job), "lighthouse job is blocking");
  assert.match(job, /NITRO_PRESET: node-server/);
  const rc = JSON.parse(read("lighthouserc.json"));
  const a = rc.ci.assert.assertions;
  assert.deepEqual(a["largest-contentful-paint"], ["error", { maxNumericValue: 2500, aggregationMethod: "median" }]);
  assert.deepEqual(a["cumulative-layout-shift"], ["error", { maxNumericValue: 0.1, aggregationMethod: "median" }]);
  assert.deepEqual(a["resource-summary:script:size"], ["error", { maxNumericValue: 204800 }]);
  assert.equal(rc.ci.collect.url.length, 5);
});
