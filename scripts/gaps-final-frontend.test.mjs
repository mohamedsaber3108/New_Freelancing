import assert from "node:assert/strict";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { test } from "node:test";

// Needs a Node with type stripping (22.6+ with --experimental-strip-types, or 23.6+).
const cache = await import("../src/lib/ssr-cache.ts");
const { visibleMetrics } = await import("../src/features/help/help-logic.ts");
const { statusTone } = await import("../src/components/ui/status-tone.ts");
const { faqPageJsonLd, ogImageFor } = await import("../src/components/seo/json-ld.ts");
const { pricingFaqs } = await import("../src/features/marketing/pricing-faqs.ts");
const { pricingPlans } = await import("../src/features/marketing/content.ts");
const { PUBLIC_SWEEP } = await import("../e2e/helpers/public-routes.ts");

const read = (p) => readFileSync(p, "utf8");
const req = (path, headers = {}, method = "GET") =>
  new Request(`https://site.test${path}`, { method, headers });
const html = (status = 200, headers = {}) =>
  new Response("<html></html>", { status, headers: { "content-type": "text/html", ...headers } });

// ── spec 13 task 8: SSR cache headers ───────────────────────────────────────
test("an anonymous GET of a public page is cacheable by a shared cache", () => {
  for (const path of ["/", "/pricing", "/services/seo-audit", "/talent/ada", "/hire/react/cairo", "/legal/terms", "/services/for/design/health"]) {
    assert.equal(cache.ssrCacheControl(req(path), html()), cache.PUBLIC_CACHE_CONTROL, path);
  }
  assert.equal(cache.ssrCacheControl(req("/pricing?lang=ar"), html()), cache.PUBLIC_CACHE_CONTROL);
  assert.equal(cache.ssrCacheControl(req("/pricing/"), html()), cache.PUBLIC_CACHE_CONTROL);
});

test("a request with a cookie or an Authorization header is never cached publicly", () => {
  assert.equal(cache.ssrCacheControl(req("/pricing", { cookie: "refresh=x" }), html()), cache.PRIVATE_CACHE_CONTROL);
  assert.equal(cache.ssrCacheControl(req("/", { authorization: "Bearer t" }), html()), cache.PRIVATE_CACHE_CONTROL);
});

test("authenticated and account pages are never cached publicly", () => {
  for (const path of ["/admin", "/admin/users", "/client", "/freelancer/earnings", "/business", "/settings/profile", "/messages", "/checkout", "/pay/abc", "/account", "/login", "/register", "/contracts/1", "/finance"]) {
    assert.equal(cache.ssrCacheControl(req(path), html()), cache.PRIVATE_CACHE_CONTROL, path);
  }
});

test("only a plain 200 HTML GET or HEAD is cached: other methods, statuses and queries are private", () => {
  assert.equal(cache.ssrCacheControl(req("/pricing", {}, "POST"), html()), cache.PRIVATE_CACHE_CONTROL);
  assert.equal(cache.ssrCacheControl(req("/pricing", {}, "HEAD"), html()), cache.PUBLIC_CACHE_CONTROL);
  assert.equal(cache.ssrCacheControl(req("/pricing"), html(404)), cache.PRIVATE_CACHE_CONTROL);
  assert.equal(cache.ssrCacheControl(req("/pricing"), html(500)), cache.PRIVATE_CACHE_CONTROL);
  assert.equal(cache.ssrCacheControl(req("/pricing?utm=x"), html()), cache.PRIVATE_CACHE_CONTROL);
  assert.equal(cache.ssrCacheControl(req("/pricing?lang=fr"), html()), cache.PRIVATE_CACHE_CONTROL);
  assert.equal(cache.ssrCacheControl(req("/pricing"), html(200, { "set-cookie": "a=b" })), cache.PRIVATE_CACHE_CONTROL);
});

test("non-HTML responses and responses that already set Cache-Control are left alone", () => {
  const json = new Response("{}", { headers: { "content-type": "application/json" } });
  assert.equal(cache.ssrCacheControl(req("/pricing"), json), null);
  assert.equal(cache.ssrCacheControl(req("/pricing"), html(200, { "cache-control": "no-cache" })), null);
});

test("withSsrCache sets the header on the response it returns", () => {
  const out = cache.withSsrCache(req("/pricing"), html());
  assert.equal(out.headers.get("cache-control"), cache.PUBLIC_CACHE_CONTROL);
  assert.equal(cache.withSsrCache(req("/admin"), html()).headers.get("cache-control"), "private, no-store");
});

test("the server entry applies the cache rule", () => {
  assert.match(read("src/server.ts"), /withSsrCache\(request/);
});

// ── spec 14 task 1: homepage metrics display rule ───────────────────────────
test("the homepage shows a metric only when the API value is at or above its minimum sample", () => {
  const at = "2030-01-01T00:00:00Z";
  const shown = visibleMetrics({
    minSample: 30,
    metrics: [
      { key: "published_services", value: 30, asOf: at },
      { key: "verified_providers", value: 29, asOf: at },
    ],
  });
  assert.deepEqual(shown.map((m) => m.key), ["published_services"]);
  assert.deepEqual(visibleMetrics({ minSample: 30, metrics: [] }), []);
  assert.deepEqual(visibleMetrics(undefined), []);
});

test("the homepage renders the metrics block, which renders nothing without values", () => {
  assert.match(read("src/routes/index.tsx"), /<HomeMetrics \/>/);
  const block = read("src/features/help/home-metrics.tsx");
  assert.match(block, /if \(rows\.length === 0\) return null/);
  assert.match(block, /IS_MOCK_TRANSPORT/);
  assert.match(read("src/services/help.ts"), /"\/public\/homepage-metrics"/);
});

// ── spec 14 task 3: every pricing and FAQ claim has a source ────────────────
test("docs/faq-sources.md lists every FAQ question and every plan line", () => {
  const doc = read("docs/faq-sources.md");
  for (const f of pricingFaqs) assert.ok(doc.includes(f.q), `no source row for: ${f.q}`);
  for (const plan of pricingPlans) {
    for (const line of plan.features) {
      if (line.startsWith("Everything in")) continue;
      assert.ok(doc.includes(line), `no source row for plan line: ${line}`);
    }
  }
});

test("no plan price or per-plan fee percentage is shown without a backend source", () => {
  const text = JSON.stringify(pricingPlans) + JSON.stringify(pricingFaqs);
  assert.doesNotMatch(text, /\$\s?\d/);
  assert.doesNotMatch(text, /\d+(\.\d+)?\s?%/);
  assert.doesNotMatch(text, /\d+ days/);
});

test("the answers name the behaviour the backend code has", () => {
  const funding = read("backend/apps/finance/funding.py");
  assert.match(funding, /def fund_first_milestone/);
  assert.match(read("backend/apps/engagement/milestones.py"), /auto_release_days/);
  assert.match(read("backend/apps/finance/refunds.py"), /def cancel_before_start/);
  assert.match(read("backend/apps/finance/commerce.py"), /written change orders/);
});

// ── spec 14 task 4: shared components, no duplicate implementations ─────────
test("one StatusPill and one table implementation exist", () => {
  const walk = (dir) =>
    readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
      e.isDirectory() ? walk(`${dir}/${e.name}`) : [`${dir}/${e.name}`],
    );
  const files = walk("src").filter((f) => /\.tsx?$/.test(f));
  const defs = (re) => files.filter((f) => re.test(read(f)));
  assert.deepEqual(defs(/export function StatusPill\b|function StatusPill\(/), ["src/components/ui/status-pill.tsx"]);
  assert.deepEqual(defs(/<table\b/).filter((f) => /data-table|kit\.tsx/.test(f)), ["src/components/ui/data-table.tsx"]);
  assert.match(read("src/features/org/kit.tsx"), /UiDataTable/);
  for (const f of ["src/features/freelancer/kit.tsx", "src/features/org/kit.tsx"]) {
    assert.doesNotMatch(read(f), /const MODERATION_PILLS/);
  }
});

test("statusTone maps words to tones", () => {
  assert.equal(statusTone("paid"), "success");
  assert.equal(statusTone("overdue"), "error");
  assert.equal(statusTone("in_review"), "warning");
  assert.equal(statusTone("whatever"), "neutral");
});

test("PageSkeleton, OfflineBanner and Timeline exist and are wired in", () => {
  const states = read("src/components/states/state-views.tsx");
  assert.match(states, /export function PageSkeleton/);
  assert.match(states, /export function OfflineBanner/);
  assert.match(read("src/routes/__root.tsx"), /<OfflineBanner \/>/);
  assert.match(read("src/router.tsx"), /defaultPendingComponent: PageSkeleton/);
  assert.match(read("src/components/ui/timeline.tsx"), /export function Timeline/);
  assert.match(read("src/features/org/disputes.tsx"), /<Timeline/);
  assert.match(read("src/features/admin/disputes-desk.tsx"), /<Timeline/);
  const msgs = read("src/i18n/messages.ts");
  assert.equal((msgs.match(/"state\.offline\.banner"/g) ?? []).length, 2, "English and Arabic");
});

test("plain-string money goes through one shared formatter", () => {
  const shared = read("src/design-system/money-text.ts");
  assert.match(shared, /export const money/);
  for (const f of ["src/features/engagement/journey-kit.tsx", "src/features/freelancer/kit.tsx"]) {
    const src = read(f);
    assert.match(src, /from "@\/design-system\/money-text"/, f);
    assert.doesNotMatch(src, /export const money =/, f);
  }
  // KeyValue and similar JSX sites use MoneyAmount, not a string.
  assert.doesNotMatch(read("src/features/freelancer/kit.tsx"), /Intl\.NumberFormat/);
});

// ── spec 14 task 6: the axe sweep covers public routes ──────────────────────
test("every route in the public axe sweep is a real route file", () => {
  const files = readdirSync("src/routes");
  const exists = (p) => {
    const name = p === "/" ? "index" : p.slice(1).replace(/\//g, ".");
    return files.some((f) => f === `${name}.tsx` || f === `${name}.index.tsx`);
  };
  for (const p of PUBLIC_SWEEP) assert.ok(exists(p), p);
  assert.ok(PUBLIC_SWEEP.length >= 25);
  assert.match(read("e2e/a11y-locales.spec.ts"), /PUBLIC_SWEEP/);
});

// ── spec 15 tasks 1, 2, 4 ───────────────────────────────────────────────────
test("og:image uses the entity image only when it is a safe absolute URL", () => {
  assert.equal(ogImageFor({ image: "https://site.test/media/avatars/a.png" }), "https://site.test/media/avatars/a.png");
  for (const bad of ["", undefined, "/media/a.png", "javascript:alert(1)", 'https://x.test/a"b', "https://x.test/a b"]) {
    assert.equal(ogImageFor({ image: bad }), undefined, String(bad));
  }
  const head = read("src/components/seo/catalog-head.ts");
  assert.match(head, /ogImageFor\(loaded\)/);
  assert.match(read("src/components/marketing/page-kit.tsx"), /image = DEFAULT_OG_IMAGE/);
});

const stripComments = (s) => s.replace(/\/\*[\s\S]*?\*\//g, "").replace(/^\s*\/\/.*$/gm, "");

test("FAQPage is used only where the same questions are shown, and no rating markup exists", () => {
  const walk = (dir) =>
    readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
      e.isDirectory() ? walk(`${dir}/${e.name}`) : [`${dir}/${e.name}`],
    );
  const files = walk("src").filter((f) => /\.tsx?$/.test(f) && f !== "src/components/seo/json-ld.ts");
  const users = files.filter((f) => /faqPageJsonLd\(/.test(stripComments(read(f))));
  // The second user is the /hire/$skill/$city FAQ block: it writes the markup next to the visible
  // questions and returns early (no markup) when none render (checked in components-render.test.mjs).
  assert.deepEqual(users, ["src/components/seo/landing-extras.tsx", "src/routes/pricing.tsx"]);
  const extras = stripComments(read("src/components/seo/landing-extras.tsx"));
  assert.ok(extras.indexOf("items.length === 0") < extras.indexOf("faqPageJsonLd("));
  const page = read("src/routes/pricing.tsx");
  assert.match(page, /faqPageJsonLd\(pricingFaqs\)/);
  assert.match(page, /pricingFaqs\.map/);
  for (const f of files) {
    assert.doesNotMatch(stripComments(read(f)), /aggregateRating|"@type"\s*:\s*"(AggregateRating|Review)"|@type: "(AggregateRating|Review)"/i, f);
  }
  assert.equal(faqPageJsonLd([]), null);
  assert.ok(existsSync("docs/seo-structured-data.md"));
});

test("the service category x industry page follows the same noindex rule as the skill x city page", () => {
  const route = read("src/routes/services.for.$category.$industry.tsx");
  assert.match(route, /loadSector\(params\.category, params\.industry\)/);
  assert.match(route, /!loaderData\.indexable/);
  assert.match(route, /noindex: true/);
  const seo = read("backend/apps/growth/seo.py");
  assert.match(seo, /"sectors"/);
  assert.match(seo, /landing_decision\(len\(group\["providers"\]\)\)/);
  assert.match(read("src/components/seo/seo-api.ts"), /\/seo\/sector\//);
});
