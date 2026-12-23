import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

const { windowFor, nearBottom, VIRTUALISE_FROM } = await import("../src/lib/virtual-window.ts");

const rows = (n, h = 100) => Array.from({ length: n }, () => h);

test("an empty list has an empty window", () => {
  assert.deepEqual(windowFor([], 0, 500), { start: 0, end: 0, padTop: 0, padBottom: 0, total: 0 });
});

test("at the top: the rows in view plus overscan, and padding for the rest", () => {
  const w = windowFor(rows(1000), 0, 500, 2);
  assert.equal(w.start, 0);
  assert.equal(w.end, 5 + 2); // rows 0-4 are in view, 2 more below
  assert.equal(w.padTop, 0);
  assert.equal(w.padBottom, (1000 - w.end) * 100);
  assert.equal(w.total, 100_000);
});

test("in the middle: rows around the scroll position and exact padding on both sides", () => {
  const w = windowFor(rows(1000), 50_000, 500, 3);
  assert.equal(w.start, 500 - 3);
  assert.equal(w.padTop, w.start * 100);
  assert.ok(w.end >= 505 + 3);
  assert.equal(w.padTop + (w.end - w.start) * 100 + w.padBottom, w.total);
});

test("at the bottom: the last row is drawn and nothing is left below", () => {
  const w = windowFor(rows(1000), 100_000 - 500, 500, 2);
  assert.equal(w.end, 1000);
  assert.equal(w.padBottom, 0);
});

test("uneven heights keep the padding sum equal to the total", () => {
  const h = Array.from({ length: 400 }, (_, i) => 40 + (i % 7) * 30);
  for (const top of [0, 1234, 9999, 20_000]) {
    const w = windowFor(h, top, 600);
    const drawn = h.slice(w.start, w.end).reduce((a, b) => a + b, 0);
    assert.equal(w.padTop + drawn + w.padBottom, w.total);
  }
});

test("scrolling past the end or above the start is clamped", () => {
  assert.equal(windowFor(rows(10), 1e9, 500).end, 10);
  assert.equal(windowFor(rows(10), -50, 500).start, 0);
});

test("a thousand rows draw a few dozen, not a thousand", () => {
  const w = windowFor(rows(1000), 30_000, 700);
  assert.ok(w.end - w.start < 30);
});

test("near-bottom decides whether a new message keeps the reader pinned", () => {
  assert.equal(nearBottom(900, 100, 1000), true);
  assert.equal(nearBottom(500, 100, 1000), false);
});

test("the thread uses the window only for long threads and the page uses it", () => {
  assert.ok(VIRTUALISE_FROM >= 100);
  const thread = readFileSync(new URL("../src/features/platform/virtual-thread.tsx", import.meta.url), "utf8");
  assert.match(thread, /items\.length >= VIRTUALISE_FROM/);
  assert.match(thread, /if \(!windowed\) return/);
  const page = readFileSync(new URL("../src/features/platform/messaging.tsx", import.meta.url), "utf8");
  assert.match(page, /<VirtualThread/);
});
