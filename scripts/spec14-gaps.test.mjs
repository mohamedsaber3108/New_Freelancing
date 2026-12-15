import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { test } from "node:test";

// Needs a Node with type stripping (22.6+ with --experimental-strip-types, or 23.6+).
const { formatMoney, formatBreakdown } = await import("../src/design-system/money-format.ts");
const { moveTaskInBoard, removeTaskFromBoard, patchNotification, markAllNotificationsRead } =
  await import("../src/hooks/optimistic.ts");
const { filterGroups, linkable } = await import("../src/navigation/visibility-core.ts");
const { SWEEP } = await import("../e2e/helpers/authenticated-routes.ts");

// ── money ───────────────────────────────────────────────────────────────────
test("formatMoney follows the locale and the currency", () => {
  assert.equal(formatMoney(1250, "USD", "en", 0), "$1,250");
  const ar = formatMoney(1250, "EGP", "ar", 0);
  assert.match(ar, /[٠-٩]/, "Arabic digits in the Arabic locale");
  assert.notEqual(ar, formatMoney(1250, "EGP", "en", 0));
});

test("formatMoney shows the code for an unknown currency instead of a wrong symbol", () => {
  assert.match(formatMoney(5, "NOPE1", "en"), /NOPE1$/);
});

test("breakdown lines use the same currency and keep their labels", () => {
  const lines = formatBreakdown([{ label: "Fee", amount: 10 }, { label: "Tax", amount: 2.5 }], "USD", "en");
  assert.deepEqual(lines, [{ label: "Fee", text: "$10.00" }, { label: "Tax", text: "$2.50" }]);
});

test("no code outside the helpers formats money with a hard-coded en-US", () => {
  for (const f of ["src/features/engagement/journey-kit.tsx", "src/features/freelancer/kit.tsx"]) {
    assert.doesNotMatch(readFileSync(f, "utf8"), /new Intl\.NumberFormat\("en-US"/, f);
  }
});

test("the checkout total shows a breakdown tooltip with translated labels", () => {
  const src = readFileSync("src/features/engagement/contract-checkout.tsx", "utf8");
  assert.match(src, /breakdown=\{\[/);
  for (const k of ["Subtotal", "Platform fee", "Taxes"]) assert.match(src, new RegExp(`tr\\("${k}"\\)`));
});

// ── optimistic updates ──────────────────────────────────────────────────────
const card = (id, columnId, position) => ({
  id, title: id, columnId, assignee: "", priority: "normal", due: null, position, milestoneId: null,
});
const board = () => ({
  columns: [
    { id: "todo", name: "To do", cards: [card("a", "todo", 0), card("b", "todo", 1)] },
    { id: "done", name: "Done", cards: [card("c", "done", 0)] },
  ],
});

test("moving a card changes its column and position and leaves the input alone", () => {
  const before = board();
  const after = moveTaskInBoard(before, "a", "done", 0);
  assert.deepEqual(after.columns[0].cards.map((c) => c.id), ["b"]);
  assert.deepEqual(after.columns[1].cards.map((c) => [c.id, c.columnId]), [["a", "done"], ["c", "done"]]);
  assert.deepEqual(before, board());
});

test("moving to an unknown card or column changes nothing", () => {
  const b = board();
  assert.equal(moveTaskInBoard(b, "zzz", "done", 0), b);
  assert.equal(moveTaskInBoard(b, "a", "nope", 0), b);
});

test("a position past the end goes last; removing a card drops it", () => {
  assert.deepEqual(moveTaskInBoard(board(), "a", "done", 99).columns[1].cards.map((c) => c.id), ["c", "a"]);
  assert.deepEqual(removeTaskFromBoard(board(), "c").columns[1].cards, []);
});

const note = (id, read) => ({ id, category: "x", title: id, body: "", at: "", read, archived: false, important: false });

test("notifications: one item is patched, read-all marks every item", () => {
  const list = { count: 2, next: null, previous: null, results: [note("1", false), note("2", false)] };
  const one = patchNotification(list, "1", { read: true });
  assert.deepEqual(one.results.map((n) => n.read), [true, false]);
  assert.equal(one.count, 2);
  assert.deepEqual(markAllNotificationsRead(list).results.map((n) => n.read), [true, true]);
  assert.deepEqual(list.results.map((n) => n.read), [false, false]);
});

test("the hooks use the helpers and roll back on error", () => {
  const platform = readFileSync("src/hooks/use-platform.ts", "utf8");
  const eng = readFileSync("src/hooks/use-engagement.ts", "utf8");
  assert.match(platform, /patchNotification/);
  assert.match(platform, /markAllNotificationsRead/);
  assert.match(eng, /moveTaskInBoard/);
  assert.equal((platform.match(/context\?\.previous/g) ?? []).length >= 2, true);
  assert.match(eng, /context\?\.previous/);
  assert.match(platform, /pending: true/, "chat send is optimistic");
  assert.match(readFileSync("src/features/workspace/task-board.tsx", "utf8"), /usePatchTask/);
});

// ── navigation hides mock routes ────────────────────────────────────────────
test("mock routes are hidden from navigation on the real API and kept on the mock transport", () => {
  const status = { "/business/analytics": "mock", "/admin": "real" };
  const groups = [{ items: [{ to: "/business/analytics" }, { to: "/admin" }, {}] }, { items: [{ to: "/business/analytics" }] }];
  assert.equal(linkable("/business/analytics", true, status), false);
  assert.equal(linkable("/business/analytics", false, status), true);
  assert.equal(linkable("/admin", true, status), true);
  const hidden = filterGroups(groups, true, status);
  assert.equal(hidden.length, 1, "a group left empty is dropped");
  assert.deepEqual(hidden[0].items, [{ to: "/admin" }, {}]);
  assert.equal(filterGroups(groups, false, status).length, 2);
  // The real generated map classifies that route as mock, and visibility.ts feeds it in.
  assert.match(readFileSync("src/navigation/route-status.ts", "utf8"), /"\/business\/analytics": "mock"/);
  assert.match(readFileSync("src/navigation/visibility.ts", "utf8"), /ROUTE_STATUS/);
});

// ── homepage claims are labelled ────────────────────────────────────────────
test("example case studies are labelled in English and Arabic", () => {
  const home = readFileSync("src/routes/index.tsx", "utf8");
  const cs = readFileSync("src/routes/case-studies.tsx", "utf8");
  assert.match(home, /tr\("Example"\)/);
  assert.match(cs, />Example</);
  const phrases = readFileSync("src/i18n/phrases.ts", "utf8");
  assert.match(phrases, /"Example":\s*"[^"]*[\u0600-\u06FF]/);
});

// ── axe sweep covers real routes ────────────────────────────────────────────
test("every route in the signed-in axe sweep is a real route file", () => {
  assert.ok(SWEEP.length >= 4);
  for (const { paths } of SWEEP) {
    for (const p of paths) {
      const base = p.slice(1).replaceAll("/", ".");
      const ok = existsSync(`src/routes/${base}.tsx`) || existsSync(`src/routes/${base}.index.tsx`);
      assert.ok(ok, `no route file for ${p}`);
    }
  }
  const spec = readFileSync("e2e/a11y-authenticated.spec.ts", "utf8");
  assert.match(spec, /expectNoSeriousA11yViolations/);
  assert.match(spec, /"en", "ar"/);
});

// ── example case studies carry no invented figures ─────────────────────────
test("example case studies contain no digits and the metrics deviation is documented", () => {
  const src = readFileSync("src/features/marketing/content.ts", "utf8");
  const block = src.slice(src.indexOf("export const caseStudies"), src.indexOf("export const blogPosts"));
  for (const field of ["title", "result", "metric"]) {
    for (const m of block.matchAll(new RegExp(`\\b${field}: "([^"]*)"`, "g"))) {
      assert.ok(!/\d/.test(m[1]), `${field} has a number: ${m[1]}`);
    }
  }
  assert.match(readFileSync("docs/route-matrix.md", "utf8"), /\/public\/homepage-metrics/);
  assert.ok(!/eyebrow="Live view"/.test(readFileSync("src/routes/how-it-works.tsx", "utf8")));
});

test("the axe sweep result is recorded with a date and counts", () => {
  const doc = readFileSync("docs/a11y-results.md", "utf8");
  assert.match(doc, /Run date: \d{4}-\d{2}-\d{2}/);
  assert.match(doc, /\| Total \| \| 96 \| 96 \| 0 \|/);
});
