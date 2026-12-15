import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

// Needs a Node with type stripping (22.6+ with --experimental-strip-types, or 23.6+).
const { wsText } = await import("../src/i18n/workspace.ts");
const src = readFileSync(new URL("../src/features/workspace/task-board.tsx", import.meta.url), "utf8");

test("cards can be dragged and columns accept a drop (native HTML drag and drop)", () => {
  assert.match(src, /<li\s+draggable/);
  assert.match(src, /e\.dataTransfer\.setData\("text\/plain", task\.id\)/);
  assert.match(src, /onDragOver=\{[^}]*e\.preventDefault\(\)/s);
  assert.match(src, /onDrop=\{[\s\S]*?getData\("text\/plain"\)[\s\S]*?move\(id, col\.id, col\.cards\.length\)/);
});

test("a drop is one PATCH with the column and the position, nothing else", () => {
  assert.match(src, /patch\.mutate\(\{ id, body: \{ columnId, position \} \}/);
});

test("every drag action also has a keyboard path: a column select and up/down buttons", () => {
  assert.match(src, /onChange=\{\(e\) => onMove\(e\.target\.value, 9999\)\}/);
  assert.match(src, /onMove\(col\.id, index - 1\)/);
  assert.match(src, /onMove\(col\.id, index \+ 1\)/);
  assert.match(src, /aria-label=\{`\$\{w\.moveUp\}/);
  assert.match(src, /aria-label=\{`\$\{w\.moveDown\}/);
});

test("the first card cannot move up and the last cannot move down", () => {
  assert.match(src, /disabled=\{index === 0\}/);
  assert.match(src, /disabled=\{index === count - 1\}/);
});

test("every workspace string the board uses exists in English and Arabic", () => {
  const used = [...new Set([...src.matchAll(/\bw\.([a-zA-Z]+)/g)].map((m) => m[1]))];
  assert.ok(used.length >= 8);
  for (const key of used) {
    assert.ok(key in wsText.en, `en missing ${key}`);
    assert.ok(key in wsText.ar, `ar missing ${key}`);
  }
});

test("dnd-kit is not installed: the board stays on native drag and drop until npm is allowed", () => {
  const pkg = JSON.parse(readFileSync(new URL("../package.json", import.meta.url), "utf8"));
  const deps = { ...pkg.dependencies, ...pkg.devDependencies };
  assert.ok(!Object.keys(deps).some((k) => k.startsWith("@dnd-kit")));
});
