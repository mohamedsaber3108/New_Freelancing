import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

// Needs a Node with type stripping (22.6+ with --experimental-strip-types, or 23.6+).
const { cleanReferralCode, captureReferralFromSearch, pendingReferralCode, clearReferralCode, REFERRAL_KEY } =
  await import("../src/lib/growth/referral-capture.ts");
const { getDeviceId, DEVICE_ID_KEY } = await import("../src/lib/growth/device-id.ts");
const { eventsForChange } = await import("../src/lib/growth/track.ts");
const { faqPageJsonLd } = await import("../src/components/seo/json-ld.ts");
const { pricingFaqs } = await import("../src/features/marketing/pricing-faqs.ts");
const { referralLink } = await import("../src/lib/growth/referral-link.ts");

const memory = () => {
  const m = new Map();
  return {
    getItem: (k) => m.get(k) ?? null,
    setItem: (k, v) => void m.set(k, String(v)),
    removeItem: (k) => void m.delete(k),
    _m: m,
  };
};

// ── sign-up code capture ────────────────────────────────────────────────────
test("a ref code is cleaned, upper-cased and kept; bad codes are ignored", () => {
  assert.equal(cleanReferralCode(" ab12cd "), "AB12CD");
  for (const bad of ["", "abc", "a b c d", "<script>", "x".repeat(17), null, undefined]) {
    assert.equal(cleanReferralCode(bad), null, String(bad));
  }
  const store = memory();
  assert.equal(captureReferralFromSearch("?utm=x&ref=ab12cd", store), "AB12CD");
  assert.equal(store.getItem(REFERRAL_KEY), "AB12CD");
  assert.equal(pendingReferralCode(store), "AB12CD");
  clearReferralCode(store);
  assert.equal(pendingReferralCode(store), null);
});

test("a link without a valid ref keeps nothing", () => {
  const store = memory();
  assert.equal(captureReferralFromSearch("?ref=%3Cb%3E", store), null);
  assert.equal(captureReferralFromSearch("", store), null);
  assert.equal(store._m.size, 0);
});

test("storage that throws never breaks the page", () => {
  const broken = {
    getItem() {
      throw new Error("blocked");
    },
    setItem() {
      throw new Error("blocked");
    },
    removeItem() {
      throw new Error("blocked");
    },
  };
  assert.equal(captureReferralFromSearch("?ref=ABCD12", broken), "ABCD12");
  assert.equal(pendingReferralCode(broken), null);
  clearReferralCode(broken);
  assert.equal(getDeviceId(broken), "");
});

// ── device id ───────────────────────────────────────────────────────────────
test("the device id is created once and then reused", () => {
  const store = memory();
  const first = getDeviceId(store);
  assert.ok(first.length >= 8);
  assert.equal(getDeviceId(store), first);
  assert.equal(store.getItem(DEVICE_ID_KEY), first);
  assert.equal(getDeviceId(null), "");
});

test("the attach call sends X-Device-Id and the transport lets headers through but not over auth", () => {
  const svc = readFileSync("src/services/growth.ts", "utf8");
  assert.match(svc, /DEVICE_ID_HEADER/);
  assert.match(svc, /\/growth\/referrals\/attach/);
  const transport = readFileSync("src/services/http-transport.ts", "utf8");
  const spread = transport.indexOf("...options.headers");
  assert.ok(spread > 0, "transport copies options.headers");
  assert.ok(spread < transport.indexOf('headers["Authorization"]'), "Authorization is set after, so it wins");
});

test("sign-in attaches a kept code once and then clears it", () => {
  const fx = readFileSync("src/features/growth/growth-effects.tsx", "utf8");
  assert.match(fx, /attachReferral\(code\)/);
  assert.match(fx, /clearReferralCode\(\)/);
  assert.match(fx, /IS_MOCK_TRANSPORT/);
});

// ── analytics events ────────────────────────────────────────────────────────
test("events fire on the change to true and not on repeats", () => {
  const base = { briefConfirmed: false, path: null };
  assert.deepEqual(eventsForChange(base, { briefConfirmed: true, path: null }), ["brief_ready"]);
  assert.deepEqual(eventsForChange({ briefConfirmed: true, path: null }, { briefConfirmed: true, path: null }), []);
  assert.deepEqual(eventsForChange(base, { briefConfirmed: false, path: "talent" }), ["route_chosen"]);
  assert.deepEqual(eventsForChange({ briefConfirmed: true, path: "talent" }, { briefConfirmed: true, path: "talent" }), []);
  assert.deepEqual(eventsForChange({ briefConfirmed: true, path: "talent" }, { briefConfirmed: false, path: null }), []);
  assert.deepEqual(eventsForChange({ briefConfirmed: true, path: "a" }, { briefConfirmed: true, path: "b" }), ["route_chosen"]);
});

test("the two browser events match the names the server accepts", () => {
  const py = readFileSync("backend/apps/growth/analytics.py", "utf8");
  assert.match(py, /CLIENT_EVENT_NAMES = frozenset\(\{"brief_ready", "route_chosen"\}\)/);
  assert.match(py, /"contract_signed"/);
});

// ── staff referral screen ───────────────────────────────────────────────────
test("the staff growth page has the held-referral section with reason dialog and both languages", () => {
  const page = readFileSync("src/features/admin/growth-page.tsx", "utf8");
  assert.match(page, /heldReferrals/);
  assert.match(page, /reviewReferral/);
  assert.match(page, /ReasonDialog/);
  const admin = readFileSync("src/i18n/admin.ts", "utf8");
  const keys = [...admin.matchAll(/"(admin\.growth\.referrals\.[a-z_.]+|admin\.growth\.step\.contract_signed)":/g)].map((m) => m[1]);
  const counts = new Map();
  for (const k of keys) counts.set(k, (counts.get(k) ?? 0) + 1);
  assert.ok(counts.size >= 18);
  for (const [k, n] of counts) assert.equal(n, 2, `${k} must exist once in en and once in ar`);
});

// ── referral page ───────────────────────────────────────────────────────────
test("the referral link is the site address plus ?ref=CODE", () => {
  assert.equal(referralLink("https://x.test", "AB12CD"), "https://x.test/?ref=AB12CD");
  assert.match(readFileSync("src/features/growth/referral-page.tsx", "utf8"), /referralLink\(window\.location\.origin/);
  assert.match(readFileSync("src/routes/settings.referrals.tsx", "utf8"), /"\/settings\/referrals"/);
  assert.match(readFileSync("src/navigation/route-status.ts", "utf8"), /"\/settings\/referrals": "real"/);
});

// ── FAQPage ─────────────────────────────────────────────────────────────────
test("FAQPage is built from real questions and answers only", () => {
  assert.equal(faqPageJsonLd([]), null);
  assert.equal(faqPageJsonLd([{ q: "x", a: " " }, { q: "", a: "y" }]), null);
  const doc = faqPageJsonLd([{ q: " Q1 ", a: "A1" }, { q: "", a: "dropped" }]);
  assert.equal(doc["@type"], "FAQPage");
  assert.deepEqual(doc.mainEntity, [{ "@type": "Question", name: "Q1", acceptedAnswer: { "@type": "Answer", text: "A1" } }]);
});

test("the pricing page marks up exactly the FAQ it shows, and no cancellation period is invented", () => {
  const doc = faqPageJsonLd(pricingFaqs);
  assert.equal(doc.mainEntity.length, pricingFaqs.length);
  const page = readFileSync("src/routes/pricing.tsx", "utf8");
  assert.match(page, /pricingFaqs\.map/);
  assert.match(page, /faqPageJsonLd\(pricingFaqs\)/);
  assert.doesNotMatch(JSON.stringify(pricingFaqs), /\d+ days/);
});
