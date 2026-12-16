import assert from "node:assert/strict";
import { test } from "node:test";

import { read } from "./lib/admin-keys.mjs";

// Needs a Node with type stripping (22.6+ with --experimental-strip-types, or 23.6+).
const g = await import("../src/features/freelancer/growth-logic.ts");
const { growthText } = await import("../src/i18n/growth.ts");

test("proposal assistant: save-as-draft needs a letter, a positive price and a 3-letter currency", () => {
  assert.equal(g.canSaveDraft("A".repeat(20), "100", "EGP"), true);
  assert.equal(g.canSaveDraft("short", "100", "EGP"), false);
  assert.equal(g.canSaveDraft("A".repeat(20), "0", "EGP"), false);
  assert.equal(g.canSaveDraft("A".repeat(20), "", "EGP"), false);
  assert.equal(g.canSaveDraft("A".repeat(20), "100", "EG"), false);
  assert.equal(g.canSaveDraft("A".repeat(20), "100", "E1P"), false);
});

test("proposal assistant: the draft payload has the request, the edited letter and an optional timeline", () => {
  const base = { requestId: "r1", letter: "L", price: "10", currency: "EGP" };
  assert.deepEqual(g.draftPayload({ ...base, timeline: "  " }), {
    requestId: "r1", coverLetter: "L", price: "10", currency: "EGP",
  });
  assert.equal(g.draftPayload({ ...base, timeline: " 3 weeks " }).timeline, "3 weeks");
});

test("proposal assistant: blocked only when the free quota is used up", () => {
  assert.equal(g.quotaBlocked({ unlimited: false, remaining: 0 }), true);
  assert.equal(g.quotaBlocked({ unlimited: false, remaining: 3 }), false);
  assert.equal(g.quotaBlocked({ unlimited: true, remaining: null }), false);
  assert.equal(g.quotaBlocked(undefined), false);
});

test("proposal assistant source uses proposal.draft, the shared rules, and saves a draft, never sends", () => {
  const src = read("src/features/freelancer/growth.tsx");
  assert.match(src, /"proposal\.draft"/);
  assert.match(src, /canSaveDraft\(letter, price, currency\)/);
  assert.match(src, /draftPayload\(/);
  assert.match(src, /createDraftProposal|useCreateDraftProposal/);
  assert.doesNotMatch(src, /sendProposal/);
  assert.match(read("src/routes/freelancer.opportunities.tsx"), /ProposalAssistant/);
});

test("plan actions: no price, no button; Pro off shows nothing; active shows cancel only", () => {
  const prices = [{ interval: "monthly" }, { interval: "annual" }];
  assert.deepEqual(g.planActions({ enabled: false, active: false, prices }), { subscribe: [], cancel: false });
  assert.deepEqual(g.planActions({ enabled: true, active: false, prices: [] }), { subscribe: [], cancel: false });
  assert.deepEqual(g.planActions({ enabled: true, active: false, prices }), { subscribe: ["monthly", "annual"], cancel: false });
  assert.deepEqual(g.planActions({ enabled: true, active: true, prices }), { subscribe: [], cancel: true });
});

test("profile address rules match the server", () => {
  assert.equal(g.checkSlug("my-name"), "ok");
  assert.equal(g.checkSlug("My-Name"), "ok");
  for (const bad of ["ab", "has space", "-lead", "trail-", "a--b", "x".repeat(41), ""]) {
    assert.equal(g.checkSlug(bad), "format", bad);
  }
  assert.equal(g.checkSlug("admin"), "reserved");
  const server = read("backend/apps/platform/freelancer_pro.py");
  const reserved = server.match(/RESERVED = frozenset\(\s*"([^"]+)"/)[1].split(/\s+/).filter(Boolean);
  for (const word of reserved) assert.equal(g.checkSlug(word.length < 3 ? `${word}xx` : word), word.length < 3 ? "ok" : "reserved", word);
  assert.match(server, new RegExp(`SLUG_MIN, SLUG_MAX = ${g.SLUG_MIN}, ${g.SLUG_MAX}`));
});

test("review comment limits match the server", () => {
  assert.equal(g.validReviewComment("x".repeat(19)), false);
  assert.equal(g.validReviewComment("x".repeat(20)), true);
  assert.equal(g.validReviewComment("x".repeat(2001)), false);
  const server = read("backend/apps/platform/freelancer_mentor.py");
  assert.match(server, /MIN_COMMENT = 20/);
  assert.match(server, /MAX_COMMENT = 2000/);
});

test("pro and review services call endpoints the backend serves", () => {
  const svc = read("src/services/index.ts");
  const urls = read("backend/apps/platform/urls.py");
  for (const p of ["freelancer/pro/subscribe", "freelancer/pro/cancel", "freelancer/pro/profile-url", "freelancer/review-requests", "freelancer/review-queue"]) {
    assert.ok(svc.includes(`/${p}`), `service ${p}`);
    assert.ok(urls.includes(`"${p}`), `backend ${p}`);
  }
});

test("growth text: Arabic has exactly the English keys, none empty, all in Arabic letters", () => {
  assert.deepEqual(Object.keys(growthText.en).sort(), Object.keys(growthText.ar).sort());
  for (const [k, v] of Object.entries(growthText.ar)) {
    assert.ok(v.trim() && /[\u0600-\u06FF]/.test(v), k);
  }
});

test("launchpad shows the review block from the server state and plan panel the Pro actions", () => {
  assert.match(read("src/routes/freelancer.junior-launchpad.tsx"), /<MentorReview/);
  assert.match(read("src/features/freelancer/growth.tsx"), /<ProActions pro=\{data\.pro\} \/>/);
  assert.match(read("src/features/freelancer/growth.tsx"), /custom_profile_url/);
});
