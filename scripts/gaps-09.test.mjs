import assert from "node:assert/strict";
import { test } from "node:test";

import { adminKeys, exists, prefixes, read, twoLanguage, usedAdminKeys } from "./lib/admin-keys.mjs";

// Needs a Node with type stripping (22.6+ with --experimental-strip-types, or 23.6+).
const q = await import("../src/features/admin/queues.ts");
const d = await import("../src/features/workspace/dispute-form.ts");
const { en, ar } = await twoLanguage("src/i18n/admin-queues.ts", "queuesEn", "queuesAr");

// ── fraud queue ───────────────────────────────────────────────────────────────────────
test("fraud queue: an open signal offers confirm and dismiss, a confirmed one only restrict", () => {
  assert.deepEqual(q.fraudActions({ review_status: "open", weight: 25 }), ["confirm", "dismiss"]);
  assert.deepEqual(q.fraudActions({ review_status: "confirmed", weight: 25 }), ["restrict"]);
  assert.deepEqual(q.fraudActions({ review_status: "dismissed", weight: 25 }), []);
});

test("fraud queue: clear-hold only while a hold is on; hold band is shown as destructive", () => {
  assert.equal(q.canClearHold({ payout_hold: true }), true);
  assert.equal(q.canClearHold({ payout_hold: false }), false);
  assert.equal(q.bandVariant("hold"), "destructive");
  assert.equal(q.bandVariant("review"), "default");
  assert.equal(q.bandVariant("low"), "secondary");
});

test("fraud queue: statuses are the three the staff API filters on", () => {
  assert.deepEqual([...q.FRAUD_STATUSES], ["open", "confirmed", "dismissed"]);
  assert.match(read("backend/apps/staffapi/trust_views.py"), /\("open", "confirmed", "dismissed"\)/);
});

// ── vetting queue ─────────────────────────────────────────────────────────────────────
test("vetting queue: decisions follow the stage and only after the interview is submitted", () => {
  assert.deepEqual(q.vettingDecisions({ stage: "interview", interview: { submitted: true } }), ["pass", "fail"]);
  assert.deepEqual(q.vettingDecisions({ stage: "interview", interview: { submitted: false } }), []);
  assert.deepEqual(q.vettingDecisions({ stage: "interview", interview: null }), []);
  assert.deepEqual(q.vettingDecisions({ stage: "portfolio", interview: null }), ["approve", "reject"]);
  for (const stage of ["skill_test", "approved", "rejected"]) {
    assert.deepEqual(q.vettingDecisions({ stage, interview: null }), []);
  }
  assert.equal(q.awardsBadge("approve"), true);
  assert.equal(q.awardsBadge("pass"), false);
});

test("vetting queue: the stage list matches the backend stages", () => {
  const model = read("backend/apps/trust/models.py");
  for (const s of q.VETTING_STAGES) assert.ok(model.includes(`"${s}"`), s);
});

// ── wiring: services, routes, nav ─────────────────────────────────────────────────────
test("staff services call endpoints the backend registers", () => {
  const svc = read("src/services/trust.ts");
  const urls = read("backend/apps/staffapi/urls.py");
  for (const path of ["staff/fraud/signals", "staff/fraud/profiles", "staff/vetting"]) {
    assert.ok(svc.includes(`/${path}`), `service uses ${path}`);
    assert.ok(urls.includes(`"${path}"`), `backend registers ${path}`);
  }
  for (const frag of ["/review", "/restrict", "/clear-hold", "/decision"]) {
    assert.ok(svc.includes(frag) && urls.includes(frag.slice(1)), frag);
  }
});

test("both queues have a route, a nav section and the staff permission the backend checks", () => {
  assert.ok(exists("src/routes/admin.fraud.tsx") && exists("src/routes/admin.vetting.tsx"));
  const sections = read("src/features/admin/sections.ts");
  assert.match(sections, /to: "\/admin\/fraud"[\s\S]*?permission: "fraud\.review"/);
  assert.match(sections, /to: "\/admin\/vetting"[\s\S]*?permission: "verification\.decide"/);
  const views = read("backend/apps/staffapi/trust_views.py");
  assert.match(views, /required_permission = "fraud\.review"/);
  assert.match(views, /required_permission = "verification\.decide"/);
});

test("fraud and vetting pages only use admin keys that exist in English and Arabic", () => {
  const known = adminKeys();
  for (const file of ["src/features/admin/fraud-page.tsx", "src/features/admin/vetting-page.tsx"]) {
    for (const key of usedAdminKeys(file)) assert.ok(known.has(key), `${file}: ${key}`);
    for (const prefix of prefixes(file)) {
      assert.ok([...known].some((k) => k.startsWith(prefix)), `${file}: prefix ${prefix}`);
    }
  }
});

test("queue strings: Arabic has exactly the English keys, no empty value, Arabic letters present", () => {
  assert.deepEqual(Object.keys(en).sort(), Object.keys(ar).sort());
  for (const [k, v] of Object.entries(ar)) {
    assert.ok(String(v).trim(), k);
    assert.ok(/[\u0600-\u06FF]/.test(v), `${k} has no Arabic letters`);
  }
  // every rule name the backend writes has a label
  const fraud = read("backend/apps/trust/fraud.py");
  const rules = [...fraud.matchAll(/\b(?:u|user), "([a-z_]+)", \d+,/g)].map((m) => m[1]);
  assert.ok(rules.length >= 6);
  for (const r of rules) assert.ok(`admin.fraud.rule.${r}` in en, r);
});

// ── spec 08 button -> spec 09 function ────────────────────────────────────────────────
test("workspace dispute form: codes and limits match the server", () => {
  const server = read("backend/apps/trust/disputes.py");
  const m = server.match(/REASONS = \(([^)]*)\)/);
  const codes = [...m[1].matchAll(/"([a-z_]+)"/g)].map((x) => x[1]);
  assert.deepEqual([...d.DISPUTE_CODES], codes);
  assert.ok(read("backend/apps/engagement/delivery.py").includes("len(reason) < 10"));
  assert.equal(d.MIN_DISPUTE_REASON, 10);
});

test("workspace dispute form: ready only with a known code and 10 to 2000 characters", () => {
  assert.equal(d.disputeReady("too short", "other"), false);
  assert.equal(d.disputeReady("Nothing was delivered.", "other"), true);
  assert.equal(d.disputeReady("Nothing was delivered.", "bogus"), false);
  assert.equal(d.disputeReady("x".repeat(2001), "quality"), false);
  assert.equal(d.canOpenDispute("submitted"), true);
  assert.equal(d.canOpenDispute("released"), false);
  assert.equal(d.canOpenDispute(undefined), false);
});

test("workspace milestones tab sends the reason code to the dispute endpoint", () => {
  assert.match(read("src/features/workspace/milestones-tab.tsx"), /disputeMilestone\(ms\.id, r, code\)/);
  assert.match(read("src/services/engagement.ts"), /\{ reason, reasonCode \}/);
});

test("workspace text has a label for every dispute code in both languages", async () => {
  const { wsText } = await import("../src/i18n/workspace.ts");
  for (const lang of ["en", "ar"]) {
    for (const c of d.DISPUTE_CODES) assert.ok(wsText[lang][`disputeCode_${c}`], `${lang} ${c}`);
  }
});

// ── skill-test timer and trust chips (audit gaps for tasks 3 and 5) ───────────────────
test("skill-test timer: counts against the server clock and never goes below zero", async () => {
  const c = await import("../src/features/trust/countdown.ts");
  const device = 1_700_000_000_000;
  const serverNow = new Date(device + 60_000).toISOString(); // device clock is one minute slow
  const offset = c.clockOffsetMs(serverNow, device);
  assert.equal(offset, 60_000);
  const expires = new Date(device + 60_000 + 90_000).toISOString(); // 90 s on the server clock
  assert.equal(c.secondsLeft(expires, offset, device), 90);
  assert.equal(c.secondsLeft(expires, offset, device + 100_000), 0);
  assert.deepEqual(c.clockParts(125), { minutes: 2, seconds: 5 });
  assert.deepEqual(c.clockParts(-4), { minutes: 0, seconds: 0 });
  assert.match(read("src/features/trust/skill-tests.tsx"), /secondsLeft\(/);
});

test("trust chips: every badge kind the backend awards has a label", () => {
  const model = read("backend/apps/trust/models.py");
  const kinds = [...model.slice(model.indexOf("class BadgeKind")).split("\n\n")[0].matchAll(/= "([a-z_]+)"/g)].map((m) => m[1]);
  assert.deepEqual(kinds.sort(), ["business_verified", "fast_responder", "identity_verified", "skill_tested", "usam_verified_pro"]);
  const ui = read("src/features/platform/trust.tsx");
  for (const k of kinds) assert.ok(ui.includes(`${k}:`), k);
});

test("verification status page reads the server status and the backend serves it", () => {
  assert.match(read("src/features/trust/verification-decisions.tsx"), /verificationStatus/);
  assert.match(read("src/services/trust.ts"), /"\/trust\/verification-status"/);
  assert.match(read("backend/apps/trust/urls.py"), /trust\/verification-status/);
});

test("dispute desk summary is the rule baseline and says so; AI is only advice", () => {
  const page = read("src/features/admin/disputes-desk.tsx");
  assert.match(page, /rule-based baseline/);
  assert.match(read("src/services/trust.ts"), /baseline: DisputeSummary/);
});
