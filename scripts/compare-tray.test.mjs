import assert from "node:assert/strict";
import { after, before, beforeEach, test } from "node:test";

import { SEED_SOURCE, cleanup, loadModule } from "./lib/render.mjs";

// Spec 11 task 8: the compare tray and the side-by-side table, rendered for real
// (react-dom/server) from the same zustand store the cards write to.
const STUBS = { "@tanstack/react-router": new URL("./lib/stub-router.mjs", import.meta.url).pathname };

let m;
before(async () => {
  m = await loadModule(
    SEED_SOURCE +
      `
    import { createElement } from "react";
    import { renderToStaticMarkup } from "react-dom/server";
    import { CompareTray, ComparisonTable } from "@/features/discovery/compare-tray";
    import { MAX_COMPARE_ITEMS, useDiscoveryStore } from "@/stores/discovery-store";
    import { usePreferencesStore } from "@/stores/preferences-store";
    export { MAX_COMPARE_ITEMS, useDiscoveryStore };

    export function tray(items) {
      seed(usePreferencesStore, { locale: "en" });
      seed(useDiscoveryStore, { compare: items });
      return renderToStaticMarkup(createElement(CompareTray));
    }
    export function table(items) {
      seed(usePreferencesStore, { locale: "en" });
      return renderToStaticMarkup(createElement(ComparisonTable, { items }));
    }
  `,
    { stubs: STUBS },
  );
});
after(cleanup);
beforeEach(() => m.useDiscoveryStore.setState({ compare: [] }));

const item = (id, over = {}) => ({
  id,
  kind: "talent",
  title: `Talent ${id}`,
  subtitle: `Sub ${id}`,
  providerName: "P",
  initials: "P",
  rating: 4.76,
  reviewCount: 12,
  price: { amount: "400", currency: "USD" },
  priceSuffix: "/hr",
  matchScore: 90,
  matchReasons: [{ label: "Skills match" }, { label: "Same timezone" }],
  facets: { availability: "Now" },
  compare: { skills: "", evidence: "", experience: "", outcome: "", reviews: "", price: "", availability: "", risk: "", timeline: "" },
  ...over,
});

test("an empty selection renders nothing", () => {
  assert.equal(m.tray([]), "");
});

test("one pick: count, the title, a remove button, and Compare is disabled until there are two", () => {
  const html = m.tray([item("a")]);
  assert.ok(html.includes("Comparing 1/4") || html.replace(/<!-- -->/g, "").includes("Comparing 1/4"));
  assert.ok(html.includes("Talent a"));
  assert.ok(html.includes('aria-label="Remove Talent a from compare"'));
  assert.equal(html.split('disabled=""').length - 1, 1, "only the Compare button is disabled");
});

test("two picks enable Compare, and Clear is there", () => {
  const html = m.tray([item("a"), item("b")]);
  assert.ok(html.replace(/<!-- -->/g, "").includes("Comparing 2/4"));
  assert.ok(!html.includes('disabled=""'), "Compare is enabled");
  assert.ok(html.includes("Clear"));
});

test("the store takes at most 4 and a second toggle removes", () => {
  const { toggleCompare } = m.useDiscoveryStore.getState();
  for (const id of ["a", "b", "c", "d", "e"]) m.useDiscoveryStore.getState().toggleCompare(item(id));
  assert.equal(m.useDiscoveryStore.getState().compare.length, m.MAX_COMPARE_ITEMS);
  assert.equal(m.MAX_COMPARE_ITEMS, 4);
  assert.deepEqual(m.useDiscoveryStore.getState().compare.map((i) => i.id), ["a", "b", "c", "d"]);
  toggleCompare(item("b"));
  assert.deepEqual(m.useDiscoveryStore.getState().compare.map((i) => i.id), ["a", "c", "d"]);
  m.useDiscoveryStore.getState().clearCompare();
  assert.equal(m.useDiscoveryStore.getState().compare.length, 0);
});

test("the full tray shows 4/4", () => {
  const html = m.tray(["a", "b", "c", "d"].map((id) => item(id)));
  assert.ok(html.replace(/<!-- -->/g, "").includes("Comparing 4/4"));
});

test("table: one column per item and the base rows from the item's own fields", () => {
  const html = m.table([item("a"), item("b", { rating: 4.2, reviewCount: 3, price: { amount: "250", currency: "USD" } })]);
  for (const label of ["Price", "Rating", "Availability", "Relevant work", "Why it matches"]) assert.ok(html.includes(label), label);
  assert.ok(html.includes("Talent a") && html.includes("Talent b") && html.includes("Sub a"));
  assert.ok(html.includes("$400/hr") && html.includes("$250/hr"));
  assert.ok(html.includes("4.8 (12)") && html.includes("4.2 (3)"));
  assert.ok(html.includes("Skills match · Same timezone"));
  assert.ok(html.includes("Now"), "availability comes from facets");
});

test("table: a value the card does not carry is a dash, never a guess", () => {
  const html = m.table([item("a", { price: null, reviewCount: 0, matchReasons: [], facets: {} }), item("b", { price: null, reviewCount: 0, matchReasons: [], facets: {} })]);
  assert.ok(html.includes("—"));
  assert.ok(!html.includes("0.0") && !html.includes("$0"));
});

test("table: text rows show only when at least one card has them", () => {
  const none = m.table([item("a"), item("b")]);
  for (const label of ["Skills", "Experience", "Outcome", "Risk", "Timeline"]) assert.ok(!none.includes(`>${label}<`), label);
  const some = m.table([item("a", { compare: { ...item("a").compare, risk: "Low", outcome: "Launch in 4 weeks" } }), item("b")]);
  assert.ok(some.includes(">Risk<") && some.includes(">Outcome<"));
  assert.ok(!some.includes(">Timeline<"));
  assert.ok(some.includes("Low") && some.includes("Launch in 4 weeks"));
});

test("table: price falls back to the card's own compare text, then evidence for work", () => {
  const html = m.table([
    item("a", { price: null, compare: { ...item("a").compare, price: "From $90 per task", evidence: "12 shipped apps" } }),
    item("b"),
  ]);
  assert.ok(html.includes("From $90 per task") && html.includes("12 shipped apps"));
});
