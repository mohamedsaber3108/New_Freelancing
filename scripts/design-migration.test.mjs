import assert from "node:assert/strict";
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import { test } from "node:test";

// Ratchet for the shared-components migration: the strict counts of hand-made duplicates of
// Button, Input/Checkbox/Select, Card and Badge outside src/components/ui. Lower the numbers when
// you migrate one; a higher count fails the test.
const root = new URL("../src/", import.meta.url).pathname;

function files(dir) {
  return readdirSync(dir).flatMap((name) => {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) return p === join(root, "components", "ui") ? [] : files(p);
    return p.endsWith(".tsx") ? [p] : [];
  });
}
const sources = files(root).map((p) => [relative(root, p), readFileSync(p, "utf8")]);
const hits = (re) => sources.flatMap(([f, s]) => s.split("\n").filter((l) => re.test(l)).map((l) => `${f}: ${l.trim()}`));

test("raw <button> outside components/ui: only the caller-styled cookie settings trigger", () => {
  const found = hits(/<button[ >]/);
  assert.equal(found.length, 1, found.join("\n"));
  assert.match(found[0], /cookie-consent\.tsx/);
});

test("raw <input>/<textarea>/<select>: only the native expert select (kept for native selectOption)", () => {
  const found = hits(/<(input|textarea|select)[ >]/);
  assert.equal(found.length, 1, found.join("\n"));
  assert.match(found[0], /consultations-page\.tsx/);
});

test("no hand-made bg-card div (use Card)", () => {
  const found = hits(/<div[^>]*className="[^"]*rounded-(lg|xl|md)[^"]*border[^"]*bg-card/);
  assert.deepEqual(found, []);
});

test("no hand-made text pill span (use Badge)", () => {
  const found = hits(/<span[^>]*className="[^"]*rounded-full[^"]*(border|bg-)[^"]*"[^>]*>[^<{]/);
  assert.deepEqual(found, []);
});
