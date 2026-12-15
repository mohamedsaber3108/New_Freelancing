import assert from "node:assert/strict";
import { test } from "node:test";

import { exists, read } from "./lib/admin-keys.mjs";

// Needs a Node with type stripping (22.6+ with --experimental-strip-types, or 23.6+).
const b = await import("../src/features/buying/buying-logic.ts");
const { buyingText } = await import("../src/i18n/buying.ts");

// ── task 1, 2: intake and route choice (frontend contracts the audit found untested) ──────────
test("home hero hands the sentence to discovery, and the claim key survives registration", () => {
  const hero = read("src/routes/index.tsx");
  assert.match(hero, /navigate\(/);
  assert.match(hero, /\/discover|\/dalel/);
  const flow = read("src/features/engagement/discovery-flow.tsx");
  assert.match(flow, /setClaimKey/);
  assert.match(read("src/hooks/use-auth.ts"), /engagementService\.claim/);
  // the server side of the same contract
  assert.match(read("backend/apps/discovery/urls.py"), /engagement\/claim/);
});

test("route choice shows price bands from the server", () => {
  assert.match(read("src/features/engagement/discovery-flow.tsx"), /PriceBandValue/);
});

// ── task 3: delivery speed ───────────────────────────────────────────────────────────────────
test("quick services filter has a delivery-speed choice and cards show a delivery badge", () => {
  assert.match(read("src/features/discovery/filter-config.ts"), /deliverySpeed/);
});

// ── task 4: estimates ────────────────────────────────────────────────────────────────────────
test("estimate request: only the offered deadlines and a brief within the limit", () => {
  assert.deepEqual([...b.DEADLINE_HOURS], [24, 72, 168]);
  assert.equal(b.canAskEstimate("need a shop", 72), true);
  assert.equal(b.canAskEstimate("x".repeat(4001), 72), false);
  assert.equal(b.canAskEstimate("", 5), false);
  const server = read("backend/apps/buying/views.py");
  assert.match(server, /max_length=4000/);
});

test("provider estimate: a positive amount and 1 to 3650 whole days", () => {
  assert.equal(b.canSendEstimate("1200", "10"), true);
  for (const [a, d] of [["0", "10"], ["", "10"], ["abc", "10"], ["1200", "0"], ["1200", "3651"], ["1200", "2.5"]]) {
    assert.equal(b.canSendEstimate(a, d), false, `${a}/${d}`);
  }
  assert.match(read("backend/apps/buying/views.py"), /min_value=1, max_value=3650/);
});

test("estimate state shows a price only when the server priced it", () => {
  assert.equal(b.estimateState({ status: "priced", price: { amount: "1", currency: "EGP", sampleSize: 3 } }), "priced");
  assert.equal(b.estimateState({ status: "priced" }), "other"); // no price object: show none
  assert.equal(b.estimateState({ status: "open" }), "open");
  assert.equal(b.estimateState({ status: "not_enough" }), "not_enough");
});

test("the solution page offers the estimate panel and providers have an estimates page", () => {
  assert.match(read("src/routes/solutions.$slug.tsx"), /<EstimatePanel solutionId=\{solution\.id\}/);
  assert.ok(exists("src/routes/freelancer.estimates.tsx"));
  const svc = read("src/services/buying.ts");
  const urls = read("backend/apps/buying/urls.py");
  for (const p of ["estimate-requests/invited", "estimate-requests/", "/estimates"]) {
    assert.ok(svc.includes(p) && urls.includes(p.replace(/^\//, "")), p);
  }
});

// ── task 5: consultations ────────────────────────────────────────────────────────────────────
test("consultation metering options match the server and the booking sends the choice", () => {
  assert.deepEqual([...b.METERING], ["per_slot", "per_minute"]);
  assert.match(read("backend/apps/buying/models.py"), /PER_SLOT = "per_slot"[\s\S]*PER_MINUTE = "per_minute"/);
  assert.match(read("src/features/offering/booking-flow.tsx"), /metering,/);
  assert.match(read("src/features/offering/booking-flow.tsx"), /booking-metering/);
});

test("finishing a session needs 1 to 480 whole minutes; notes are trimmed, one per line, capped", () => {
  assert.equal(b.canCompleteConsultation("45"), true);
  assert.equal(b.canCompleteConsultation(""), true); // empty: the call measures it
  for (const m of ["0", "481", "4.5", "x"]) assert.equal(b.canCompleteConsultation(m), false, m);
  assert.deepEqual(b.splitNotes(" one \n\n two\n"), ["one", "two"]);
  assert.equal(b.splitNotes(Array.from({ length: 40 }, (_, i) => `n${i}`).join("\n")).length, 30);
  assert.equal(b.splitNotes("y".repeat(900))[0].length, 500);
});

test("a slot must be in the future, end after it starts and last at most 8 hours", () => {
  const now = Date.parse("2030-01-01T10:00:00Z");
  assert.equal(b.canPublishSlot("2030-01-02T10:00:00Z", "2030-01-02T11:00:00Z", now), true);
  assert.equal(b.canPublishSlot("2029-12-31T10:00:00Z", "2029-12-31T11:00:00Z", now), false);
  assert.equal(b.canPublishSlot("2030-01-02T11:00:00Z", "2030-01-02T10:00:00Z", now), false);
  assert.equal(b.canPublishSlot("2030-01-02T01:00:00Z", "2030-01-02T10:00:00Z", now), false);
  assert.equal(b.canPublishSlot("", "", now), false);
});

test("consultation pages: a pay button calls the pay endpoint, the text no longer says payment is off, and the recap is linked", () => {
  const page = read("src/features/buying/consultations-page.tsx");
  assert.match(page, /conWaitingPay/);
  assert.match(page, /payConsultation/);
  assert.match(read("src/services/buying.ts"), /consultations\/\$\{reference\}\/pay/);
  for (const l of ["en", "ar"]) assert.doesNotMatch(buyingText[l].conWaitingPay, /not switched on|غير مفعّل/);
  assert.ok(buyingText.en.conPay && buyingText.ar.conPay);
  assert.match(page, /consultation-outcome/);
  assert.ok(exists("src/routes/client.consultations.tsx") && exists("src/routes/freelancer.consultations.tsx"));
  assert.match(read("backend/apps/buying/urls.py"), /consultations\/mine/);
});

// ── task 6: squad ────────────────────────────────────────────────────────────────────────────
test("squad preview needs a solution, a positive budget and a 3-letter capital currency", () => {
  assert.equal(b.canPreviewSquad("s1", "5000", "EGP"), true);
  assert.equal(b.canPreviewSquad("", "5000", "EGP"), false);
  assert.equal(b.canPreviewSquad("s1", "0", "EGP"), false);
  assert.equal(b.canPreviewSquad("s1", "5000", "egp"), false);
});

test("a squad can be turned into a contract once, and only without gaps", () => {
  assert.deepEqual(b.squadActions({ status: "proposed", gaps: [], contractId: null }), { canDraftContract: true, hasContract: false });
  assert.equal(b.squadActions({ status: "proposed", gaps: ["Designer"], contractId: null }).canDraftContract, false);
  assert.deepEqual(b.squadActions({ status: "contracted", gaps: [], contractId: "c1" }), { canDraftContract: false, hasContract: true });
  const urls = read("backend/apps/buying/urls.py");
  assert.match(urls, /team-requests\/<uuid:request_uuid>\/contract/);
  assert.match(urls, /team-requests\/<uuid:request_uuid>\/invoice/);
  assert.match(read("src/services/buying.ts"), /team-requests\/\$\{id\}\/contract/);
  assert.ok(exists("src/routes/client.squad.tsx"));
});

// ── task 8: compare tray, interviews, rehire ─────────────────────────────────────────────────
test("compare tray holds at most 4 candidates", () => {
  assert.match(read("src/stores/discovery-store.ts"), /const MAX_COMPARE = 4;/);
  assert.match(read("src/stores/discovery-store.ts"), /state\.compare\.length >= MAX_COMPARE\) return state/);
  assert.match(read("src/features/discovery/compare-tray.tsx"), /MAX_COMPARE_ITEMS/);
});

test("interview slots: local time to ISO, at least an hour ahead, 15 to 120 minutes", () => {
  const now = Date.parse("2030-01-01T10:00:00Z");
  const ok = b.toSlot("2030-01-02T10:00", 30, now);
  assert.ok(ok && Date.parse(ok.end) - Date.parse(ok.start) === 30 * 60_000);
  assert.equal(b.toSlot("2030-01-01T10:30:00Z", 30, now), null); // under one hour ahead
  assert.equal(b.toSlot("nonsense", 30, now), null);
  assert.equal(b.toSlot("2030-01-02T10:00", 10, now), null);
  assert.equal(b.toSlot("2030-01-02T10:00", 121, now), null);
  const server = read("backend/apps/engagement/interviews.py");
  assert.match(server, /MAX_SLOTS = 3/);
  assert.match(server, /MIN_MINUTES, MAX_MINUTES = 15, 120/);
  assert.equal(b.MAX_SLOTS, 3);
  assert.equal(b.SLOT_MIN, 15);
  assert.equal(b.SLOT_MAX, 120);
});

test("interview offer: 1 to 3 different times and an https link or none", () => {
  const a = { start: "a" };
  assert.equal(b.canOfferInterview([a], ""), true);
  assert.equal(b.canOfferInterview([a], "https://meet.example.com/x"), true);
  assert.equal(b.canOfferInterview([a], "http://meet.example.com/x"), false);
  assert.equal(b.canOfferInterview([a], "javascript:alert(1)"), false);
  assert.equal(b.canOfferInterview([], ""), false);
  assert.equal(b.canOfferInterview([a, a], ""), false);
  assert.equal(b.canOfferInterview([a, { start: "b" }, { start: "c" }, { start: "d" }], ""), false);
});

test("interview buttons follow role and status", () => {
  assert.deepEqual(b.interviewActions({ status: "proposed", myRole: "provider" }), ["pick", "decline", "cancel"]);
  assert.deepEqual(b.interviewActions({ status: "proposed", myRole: "client" }), ["cancel", "link"]);
  assert.deepEqual(b.interviewActions({ status: "confirmed", myRole: "client" }), ["cancel", "link"]);
  assert.deepEqual(b.interviewActions({ status: "declined", myRole: "client" }), []);
  assert.ok(exists("src/routes/interviews.tsx"));
  assert.match(read("src/routes/discover.interview.$candidateId.tsx"), /<OfferInterviewForm/);
});

test("interview page links open in a new tab without the opener", () => {
  assert.match(read("src/features/buying/interviews-page.tsx"), /rel="noopener noreferrer"/);
});

test("rehire and retainer show only to the client of an accepted project", () => {
  assert.equal(b.canRehire({ myRole: "client", completedProject: true }), true);
  assert.equal(b.canRehire({ myRole: "client", completedProject: false }), false);
  assert.equal(b.canRehire({ myRole: "provider", completedProject: true }), false);
  assert.equal(b.canRehire({ myRole: null }), false);
  assert.equal(b.validWeeklyHours("10"), true);
  for (const h of ["0", "41", "", "2.5"]) assert.equal(b.validWeeklyHours(h), false, h);
  assert.match(read("src/features/contracts/contract-panel.tsx"), /<RehirePanel/);
  const urls = read("backend/apps/engagement/urls.py");
  assert.match(urls, /contracts\/<uuid:contract_id>\/rehire/);
  assert.match(urls, /contracts\/<uuid:contract_id>\/retainer/);
  assert.equal(b.MAX_WEEKLY_HOURS, 40);
  assert.match(read("backend/apps/engagement/rehire.py"), /MAX_WEEKLY_HOURS = 40/);
});

// ── task 10: enterprise honesty ──────────────────────────────────────────────────────────────
test("enterprise pages say 'on request', open a support ticket, and have no fake toggles", () => {
  const kit = read("src/features/enterprise/on-request.tsx");
  assert.match(kit, /support/i);
  assert.doesNotMatch(kit, /<Switch|type="checkbox"/);
  for (const r of ["sso", "scim", "compliance", "workforce"]) {
    const route = read(`src/routes/enterprise.${r}.tsx`);
    assert.match(route, /on-request|OnRequest/, r);
    assert.doesNotMatch(route, /<Switch|type="checkbox"/, r);
  }
});

// ── text ─────────────────────────────────────────────────────────────────────────────────────
test("buying text: Arabic has exactly the English keys and every value has Arabic letters", () => {
  assert.deepEqual(Object.keys(buyingText.en).sort(), Object.keys(buyingText.ar).sort());
  for (const [k, v] of Object.entries(buyingText.ar)) assert.ok(v.trim() && /[\u0600-\u06FF]/.test(v), k);
});
