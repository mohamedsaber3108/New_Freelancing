import assert from "node:assert/strict";
import { after, before, test } from "node:test";

import { SEED_SOURCE, cleanup, loadModule } from "./lib/render.mjs";

// Spec 08 tasks 1 and 9: the client's proposals panel and the risk and digest tabs.
// No browser and no jsdom: both screens are real components rendered with react-dom/server from a
// pre-filled QueryClient (what the screen shows for each server answer), and the calls the buttons
// make are the real service functions and the real decline mutation function run against a fake fetch
// (URL, method, body).
// NOT covered: a click in a browser (accept confirm box, decline reason box, 7/1 day toggle). Those
// are local state; the calls they trigger are run directly. The risk tab has no dismiss or resolve
// button: a flag is resolved by the monitor engine (backend test_risk_monitor_flags_once_...), so the
// UI contract tested here is "show what the server returns as open, and refetch the same URL".
const STUBS = { "@tanstack/react-router": new URL("./lib/stub-router.mjs", import.meta.url).pathname };

let m;
let calls;
let answer;
before(async () => {
  m = await loadModule(
    SEED_SOURCE +
      `
    import { createElement } from "react";
    import { renderToStaticMarkup } from "react-dom/server";
    import { QueryClient, QueryClientProvider, MutationObserver } from "@tanstack/react-query";
    import { ProposalsPanel, declineProposal } from "@/features/org/proposals-panel";
    import { RisksTab } from "@/features/workspace/insight-tabs";
    import { engagementService } from "@/services/engagement";
    import { I18nProvider } from "@/i18n/provider";
    import { usePreferencesStore } from "@/stores/preferences-store";
    export { QueryClient, MutationObserver, declineProposal, engagementService };

    function page(qc, node, locale) {
      seed(usePreferencesStore, { locale });
      return renderToStaticMarkup(createElement(QueryClientProvider, { client: qc },
        createElement(I18nProvider, null, node)));
    }
    export const proposals = (qc, requestId, locale = "en") =>
      page(qc, createElement(ProposalsPanel, { requestId }), locale);
    export const risks = (qc, projectId, locale = "en") =>
      page(qc, createElement(RisksTab, { projectId }), locale);
  `,
    { stubs: STUBS },
  );
  globalThis.window = { location: { origin: "https://site.test", pathname: "/", search: "" } };
  globalThis.fetch = async (url, init = {}) => {
    const u = new URL(String(url));
    calls.push({ path: u.pathname, search: u.search, method: init.method ?? "GET", body: init.body });
    return answer(u.pathname);
  };
});
after(() => {
  delete globalThis.window;
  cleanup();
});

const json = (status, data) =>
  new Response(JSON.stringify({ success: status < 400, data, message: "", errors: null }), {
    status,
    headers: { "content-type": "application/json" },
  });
const qcWith = (entries) => {
  const qc = new m.QueryClient({ defaultOptions: { queries: { retry: false } } });
  for (const [key, data] of entries) qc.setQueryData(key, data);
  return qc;
};

const prop = (over = {}) => ({
  id: "p1",
  requestId: "r1",
  requestTitle: "Logo",
  freelancerName: "Omar",
  coverLetter: "I can do it",
  price: "500.00",
  currency: "EGP",
  timeline: "5 days",
  status: "sent",
  sentAt: "2026-12-01T10:00:00Z",
  expiresAt: "2026-12-08T10:00:00Z",
  decisionReason: "",
  ...over,
});
const list = (...results) => [["engagement", "proposals"], { results, count: results.length }];

// ── task 1: the proposals panel ─────────────────────────────────────────────────────────────────
test("a sent proposal shows Shortlist, Accept and Decline, its price, and when it expires", () => {
  const html = m.proposals(qcWith([list(prop())]), "r1");
  for (const label of [">Shortlist<", ">Accept<", ">Decline<"]) assert.ok(html.includes(label), label);
  assert.ok(html.includes("Omar") && html.includes("500.00 EGP") && html.includes("5 days"));
  assert.ok(html.includes("Expires:"), "expiry line");
  assert.ok(html.includes("Waiting for your decision"), "status badge");
});

test("a shortlisted proposal cannot be shortlisted again, but can be accepted or declined", () => {
  const html = m.proposals(qcWith([list(prop({ status: "shortlisted" }))]), "r1");
  assert.ok(!html.includes(">Shortlist<"));
  assert.ok(html.includes(">Accept<") && html.includes(">Decline<"));
});

test("a closed proposal shows no buttons and no expiry; a decline reason is shown", () => {
  for (const status of ["accepted", "rejected", "not_selected", "expired", "withdrawn", "draft"]) {
    const html = m.proposals(qcWith([list(prop({ status, decisionReason: "Too expensive" }))]), "r1");
    assert.ok(!html.includes(">Accept<") && !html.includes(">Decline<") && !html.includes(">Shortlist<"), status);
    assert.ok(!html.includes("Expires:"), status);
    assert.ok(html.includes("Too expensive"), status);
  }
});

test("only this request's proposals are listed", () => {
  const html = m.proposals(
    qcWith([list(prop(), prop({ id: "p2", requestId: "r2", freelancerName: "Someone Else" }))]),
    "r1",
  );
  assert.ok(html.includes("Omar") && !html.includes("Someone Else"));
});

test("two live proposals get a compare table with name, price and timeline; one does not", () => {
  const two = m.proposals(qcWith([list(prop(), prop({ id: "p2", freelancerName: "Laila", price: "700.00" }))]), "r1");
  assert.ok(two.includes("<table") && two.includes("<caption") && two.includes("700.00 EGP"));
  const withClosed = m.proposals(qcWith([list(prop(), prop({ id: "p2", status: "rejected" }))]), "r1");
  assert.ok(!withClosed.includes("<table"), "a closed proposal is not compared");
  assert.ok(!m.proposals(qcWith([list(prop())]), "r1").includes("<table"));
});

test("no proposals: the empty state; still loading: no cards", () => {
  const empty = m.proposals(qcWith([list()]), "r1");
  assert.ok(empty.includes("Proposals received") && !empty.includes(">Accept<"));
  const loading = m.proposals(qcWith([]), "r1");
  assert.ok(!loading.includes(">Accept<") && !loading.includes("Omar"));
});

test("Arabic: buttons, status and expiry are translated", () => {
  const html = m.proposals(qcWith([list(prop())]), "r1", "ar");
  assert.ok(html.includes("العروض المستلمة") && html.includes("ينتهي"));
  assert.ok(!html.includes(">Accept<") && !html.includes("Expires"));
});

test("the calls: shortlist, accept and decline-with-reason hit the right URL with the right body", async () => {
  calls = [];
  answer = (path) =>
    path.endsWith("/accept") ? json(200, { status: "accepted", contract: { id: "k1" } }) : json(200, { status: "ok" });
  await m.engagementService.shortlist("p1");
  const accepted = await m.engagementService.accept("p1");
  const qc = qcWith([]);
  await new m.MutationObserver(qc, { mutationFn: m.declineProposal }).mutate({ id: "p1", reason: "Over budget" });
  assert.deepEqual(
    calls.map((c) => [c.method, c.path, c.body ? JSON.parse(c.body) : undefined]),
    [
      ["POST", "/api/v1/org/proposals/p1/shortlist", undefined],
      ["POST", "/api/v1/org/proposals/p1/accept", undefined],
      ["POST", "/api/v1/org/proposals/p1/decline", { reason: "Over budget" }],
    ],
  );
  assert.equal(accepted.contract.id, "k1", "the panel links to this contract after accept");
});

test("a server refusal rejects the decline call (the card then shows its error line)", async () => {
  answer = () => json(409, { detail: "closed" });
  await assert.rejects(m.declineProposal({ id: "p1", reason: "" }));
});

// ── task 9: risk flags and the progress digest ──────────────────────────────────────────────────
const risk = (over = {}) => ({
  id: "k1",
  code: "many_revisions:m1",
  title: "Many change requests",
  severity: "high",
  impact: "More than 2 requests for changes on Logo design",
  source: "monitor",
  ...over,
});
const digest = (over = {}) => ({
  headline: "3 updates this week",
  done: ["Milestone 1 released"],
  in_progress: ["Milestone 2"],
  needs_your_action: ["Approve the timesheet"],
  risks: ["No provider activity"],
  events: 3,
  period: { from: "2026-12-08", to: "2026-12-15" },
  ...over,
});
const riskCache = (rows, d = digest()) => [
  [["engagement", "risks", "p1"], { results: rows }],
  [["engagement", "digest", "p1", 7], d],
];

test("each engine flag shows its title, impact and severity; high is the destructive badge", () => {
  const rows = [
    risk(),
    risk({ id: "k2", code: "provider_silent", title: "No provider activity", severity: "medium", impact: "No activity from the provider for 5 days on Logo" }),
    risk({ id: "k3", code: "milestone_due_soon:m2", title: "A milestone is due soon", severity: "medium", impact: "Due within 48 hours and not submitted yet: Draft" }),
  ];
  const html = m.risks(qcWith(riskCache(rows)), "p1");
  for (const t of ["Many change requests", "No provider activity", "A milestone is due soon"]) assert.ok(html.includes(t), t);
  assert.ok(html.includes("More than 2 requests for changes on Logo design"));
  assert.equal(html.match(/>high</g)?.length, 1);
  assert.equal(html.match(/>medium</g)?.length, 2);
  const high = html.slice(html.indexOf(">high<") - 400, html.indexOf(">high<"));
  assert.ok(high.includes("destructive"), "high uses the destructive style");
  const med = html.slice(html.indexOf(">medium<") - 400, html.indexOf(">medium<"));
  assert.ok(!med.includes("destructive"), "medium does not");
});

test("no open flags: the 'No risks flagged.' line; Arabic too", () => {
  const html = m.risks(qcWith(riskCache([])), "p1");
  assert.ok(html.includes("No risks flagged."));
  assert.ok(m.risks(qcWith(riskCache([])), "p1", "ar").includes("لا توجد مخاطر مرصودة."));
});

test("the digest shows its headline and the four lists; an empty list is left out", () => {
  const html = m.risks(qcWith(riskCache([])), "p1");
  for (const t of ["3 updates this week", "Needs your action", "Approve the timesheet", "Done", "In progress", "Milestone 2"]) {
    assert.ok(html.includes(t), t);
  }
  const lean = m.risks(qcWith(riskCache([], digest({ done: [], in_progress: [] }))), "p1");
  assert.ok(!lean.includes(">Done<") && !lean.includes(">In progress<") && lean.includes(">Needs your action<"));
});

test("a digest with no events says there was no change", () => {
  const html = m.risks(qcWith(riskCache([], digest({ events: 0, headline: "x", needs_your_action: [], risks: [], done: [], in_progress: [] }))), "p1");
  assert.ok(html.includes("No change in this period."));
});

test("the week button is pressed by default and the day button is not", () => {
  const html = m.risks(qcWith(riskCache([])), "p1");
  assert.match(html, /aria-pressed="true"[^>]*>Last 7 days</);
  assert.match(html, /aria-pressed="false"[^>]*>Last day</);
});

test("the calls: flags come from /projects/<id>/risks; the digest sends days=7 or days=1; a resolved flag drops out on refetch", async () => {
  calls = [];
  let open = [risk()];
  answer = (path) => (path.endsWith("/risks") ? json(200, { results: open }) : json(200, digest()));
  const { engagementService: s } = m;
  assert.equal((await s.risks("p1")).results.length, 1);
  await s.digest("p1", 7);
  await s.digest("p1", 1);
  open = []; // the monitor engine resolved the flag; the server no longer lists it
  assert.equal((await s.risks("p1")).results.length, 0);
  assert.deepEqual(
    calls.map((c) => [c.method, c.path, c.search]),
    [
      ["GET", "/api/v1/projects/p1/risks", ""],
      ["GET", "/api/v1/projects/p1/digest", "?days=7"],
      ["GET", "/api/v1/projects/p1/digest", "?days=1"],
      ["GET", "/api/v1/projects/p1/risks", ""],
    ],
  );
});
