import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

// Needs a Node with type stripping (22.6+ with --experimental-strip-types, or 23.6+).
const { wsText } = await import("../src/i18n/workspace.ts");
const src = readFileSync(new URL("../src/features/workspace/task-board.tsx", import.meta.url), "utf8");

const { resolveDrop } = await import("../src/features/workspace/board-drop.ts");
const cols = [
  { id: "todo", cards: [{ id: "a" }, { id: "b" }, { id: "c" }] },
  { id: "doing", cards: [{ id: "d" }] },
  { id: "done", cards: [] },
];

test("the board uses dnd-kit with a pointer sensor and a keyboard sensor, and no native drag", () => {
  assert.match(src, /from "@dnd-kit\/core"/);
  assert.match(src, /from "@dnd-kit\/sortable"/);
  assert.match(src, /useSensor\(PointerSensor/);
  assert.match(src, /useSensor\(KeyboardSensor, \{ coordinateGetter: sortableKeyboardCoordinates \}/);
  assert.match(src, /useSortable\(\{ id: task\.id \}\)/);
  assert.match(src, /useDroppable\(\{ id: col\.id \}\)/);
  assert.ok(!/draggable\s|onDragStart=|dataTransfer/.test(src), "native HTML drag and drop is gone");
});

test("screen reader text for dragging comes from the workspace strings", () => {
  assert.match(src, /screenReaderInstructions: \{ draggable: w\.dragInstructions \}/);
  assert.match(src, /aria-label=\{`\$\{w\.dragHandle\}/);
});

test("a drop is one PATCH with the column and the position, nothing else", () => {
  assert.match(src, /patch\.mutate\(\{ id, body: \{ columnId, position \} \}/);
  assert.match(src, /resolveDrop\(\s*data\.columns/);
});

test("dropping on a card puts the dragged card at that index, in the same or another column", () => {
  assert.deepEqual(resolveDrop(cols, "a", "c"), { columnId: "todo", position: 2 });
  assert.deepEqual(resolveDrop(cols, "c", "a"), { columnId: "todo", position: 0 });
  assert.deepEqual(resolveDrop(cols, "a", "d"), { columnId: "doing", position: 0 });
});

test("dropping on a column puts the card last; an empty column works", () => {
  assert.deepEqual(resolveDrop(cols, "a", "done"), { columnId: "done", position: 0 });
  assert.deepEqual(resolveDrop(cols, "a", "doing"), { columnId: "doing", position: 1 });
});

test("nothing changes when the drop is on itself, on its own column or on nothing", () => {
  assert.equal(resolveDrop(cols, "a", "a"), null);
  assert.equal(resolveDrop(cols, "a", "todo"), null);
  assert.equal(resolveDrop(cols, "a", null), null);
  assert.equal(resolveDrop(cols, "a", "zzz"), null);
  assert.equal(resolveDrop(cols, "zzz", "a"), null);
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

test("dnd-kit is a pinned runtime dependency and has a row in docs/dependencies.md", () => {
  const pkg = JSON.parse(readFileSync(new URL("../package.json", import.meta.url), "utf8"));
  assert.ok(pkg.dependencies["@dnd-kit/core"] && pkg.dependencies["@dnd-kit/sortable"]);
  const doc = readFileSync(new URL("../docs/dependencies.md", import.meta.url), "utf8");
  assert.match(doc, /\| @dnd-kit\/core \|/);
  assert.match(doc, /\| @dnd-kit\/sortable \|/);
});
