import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { test } from "node:test";

// Needs Node with type stripping (22.18+, or --experimental-strip-types on 22.6+).
const ld = await import("../src/components/seo/json-ld.ts");

const SITE = "https://site.example.test";
const walk = (doc) => JSON.parse(ld.serializeJsonLd(doc));

// ── JSON-LD ────────────────────────────────────────────────────────────────
test("organization and website documents parse and carry only real fields", () => {
  const org = walk(ld.organizationJsonLd({ siteUrl: SITE, name: "USAM", logoPath: "/favicon.png" }));
  assert.equal(org["@type"], "Organization");
  assert.equal(org.logo, `${SITE}/favicon.png`);
  const site = walk(ld.websiteJsonLd({ siteUrl: SITE, name: "USAM", languages: ["en", "ar"] }));
  assert.equal(site["@type"], "WebSite");
  assert.deepEqual(site.inLanguage, ["en", "ar"]);
  assert.equal("potentialAction" in site, false, "no SearchAction: the search page is not a URL template");
});

test("breadcrumb list is ordered, absolute, and absent for a single crumb", () => {
  const doc = walk(
    ld.breadcrumbJsonLd(SITE, [
      { name: "Home", path: "/" },
      { name: "Services", path: "/services" },
      { name: "SEO", path: "/services/seo" },
    ]),
  );
  assert.deepEqual(
    doc.itemListElement.map((i) => [i.position, i.item]),
    [
      [1, `${SITE}/`],
      [2, `${SITE}/services`],
      [3, `${SITE}/services/seo`],
    ],
  );
  assert.equal(ld.breadcrumbJsonLd(SITE, [{ name: "Home", path: "/" }]), null);
});

test("service offers appear only when a real price and currency exist", () => {
  const base = { name: "SEO audit", path: "/services/seo", providerName: "Ada", providerPath: "/talent/ada" };
  assert.equal("offers" in walk(ld.serviceJsonLd(SITE, base)), false);
  assert.equal("offers" in walk(ld.serviceJsonLd(SITE, { ...base, priceFrom: "300.00" })), false);
  const priced = walk(ld.serviceJsonLd(SITE, { ...base, priceFrom: "300.00", currency: "USD" }));
  assert.deepEqual(priced.offers, {
    "@type": "Offer",
    price: "300.00",
    priceCurrency: "USD",
    url: `${SITE}/services/seo`,
  });
  assert.equal(priced.provider.url, `${SITE}/talent/ada`);
});

test("profile page uses Person for an individual and Organization for a team", () => {
  const person = walk(
    ld.profilePageJsonLd(SITE, { type: "Person", name: "Ada", path: "/talent/ada", location: "Cairo, EG", skills: ["React"], jobTitle: "Engineer" }),
  );
  assert.equal(person["@type"], "ProfilePage");
  assert.equal(person.mainEntity["@type"], "Person");
  assert.deepEqual(person.mainEntity.knowsAbout, ["React"]);
  const org = walk(ld.profilePageJsonLd(SITE, { type: "Organization", name: "Studio", path: "/talent/studio" }));
  assert.equal(org.mainEntity["@type"], "Organization");
  assert.equal("jobTitle" in org.mainEntity, false);
});

test("empty values are dropped, never published as empty properties", () => {
  const doc = walk(ld.profilePageJsonLd(SITE, { type: "Person", name: "Ada", path: "/talent/ada", description: "", skills: [], location: "" }));
  for (const key of ["description", "knowsAbout", "homeLocation", "jobTitle"]) {
    assert.equal(key in doc.mainEntity, false, key);
  }
});

test("no review or rating markup is ever produced", () => {
  const meta = {
    kind: "service", title: "t", description: "d", path: "/services/x", ogType: "website", noindex: false,
    breadcrumbs: [{ name: "Home", path: "/" }, { name: "Services", path: "/services" }],
    entity: { type: "Service", name: "x", priceFrom: "1.00", currency: "USD", rating: 4.9, reviewCount: 40 },
  };
  const text = ld.jsonLdForMeta(SITE, meta).map((d) => ld.serializeJsonLd(d)).join("");
  assert.doesNotMatch(text, /AggregateRating|Review|ratingValue|reviewCount/);
  assert.equal(JSON.parse(ld.serializeJsonLd(ld.jsonLdForMeta(SITE, meta)[1]))["@type"], "Service");
});

test("a value cannot close the script tag", () => {
  const text = ld.serializeJsonLd(ld.serviceJsonLd(SITE, { name: "</script><script>alert(1)</script>", path: "/services/x" }));
  assert.equal(text.includes("</script>"), false);
  assert.equal(JSON.parse(text).name, "</script><script>alert(1)</script>");
});

test("jsonLdForMeta builds breadcrumbs plus the entity document", () => {
  const meta = {
    kind: "talent", title: "t", description: "d", path: "/talent/ada", ogType: "profile", noindex: false,
    breadcrumbs: [{ name: "Home", path: "/" }, { name: "Talent", path: "/talent" }, { name: "Ada", path: "/talent/ada" }],
    entity: { type: "Person", name: "Ada" },
  };
  assert.deepEqual(ld.jsonLdForMeta(SITE, meta).map((d) => d["@type"]), ["BreadcrumbList", "ProfilePage"]);
  assert.deepEqual(ld.jsonLdForMeta(SITE, { ...meta, entity: null, breadcrumbs: [] }), []);
});

// ── robots.txt ─────────────────────────────────────────────────────────────
const robots = readFileSync(new URL("../public/robots.txt", import.meta.url), "utf8");
const disallowed = robots.split("\n").filter((l) => l.startsWith("Disallow:")).map((l) => l.slice(9).trim());
const blocked = (path) => disallowed.some((d) => d && path.startsWith(d));

test("robots.txt points at the sitemap index and blocks admin, api and account pages", () => {
  assert.match(robots, /^Sitemap: https:\/\/[^\s]+\/sitemap\.xml$/m);
  for (const p of ["/admin", "/admin/users", "/api/v1/health", "/account", "/settings/privacy", "/login", "/checkout"]) {
    assert.equal(blocked(p), true, p);
  }
  assert.match(robots, /^Allow: \/$/m);
});

test("every private route file in src/routes is blocked", () => {
  const privateRoots = new Set([
    "account", "admin", "admin-mfa", "business", "calendar", "checkout", "client", "contracts",
    "data-room", "documents", "finance", "freelancer", "messages", "notifications", "oauth",
    "onboarding", "profile-setup", "saved", "settings", "verification", "workspace", "login",
    "register", "forgot-password", "reset-password", "verify-email", "session-expired", "search",
  ]);
  const files = readdirSync(new URL("../src/routes/", import.meta.url)).filter((f) => f.endsWith(".tsx"));
  let checked = 0;
  for (const file of files) {
    const parts = file.replace(/\.tsx$/, "").split(".");
    if (!privateRoots.has(parts[0])) continue;
    const path = "/" + parts.filter((p) => p !== "index").map((p) => p.replace(/^\$/, "x")).join("/");
    assert.equal(blocked(path), true, `${file} -> ${path}`);
    checked += 1;
  }
  assert.ok(checked > 40, `only ${checked} private routes checked`);
  for (const p of ["/enterprise/sso", "/discover/contract", "/consultation-outcome/abc"]) {
    assert.equal(blocked(p), true, p);
  }
});

test("pages the sitemap lists are not blocked by robots.txt", () => {
  const py = readFileSync(new URL("../backend/apps/growth/seo.py", import.meta.url), "utf8");
  const block = py.slice(py.indexOf("STATIC_PUBLIC_PATHS = ("), py.indexOf("INDIVIDUAL_TYPES"));
  const paths = [...block.matchAll(/^\s+"(\/[^"]*)",$/gm)].map((m) => m[1]);
  assert.ok(paths.length > 20);
  for (const p of [...paths, "/talent/ada", "/services/seo", "/hire/react/cairo"]) {
    assert.equal(blocked(p), false, p);
  }
});
