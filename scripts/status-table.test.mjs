import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import {
  BEGIN,
  END,
  PROGRESS_MD,
  STATUS_MD,
  STATUSES,
  TABLE,
  countRows,
  overallLine,
  parseRows,
  renderTotals,
} from "./status-table-totals.mjs";

// The status table is the one list of every task. The totals in the table, in STATUS.md and in
// PROGRESS.md are written by scripts/status-table-totals.mjs; these tests fail when a row, a total
// or a "DONE" claim without evidence gets out of step.
const tableMd = readFileSync(TABLE, "utf8");
const rows = parseRows(tableMd);
const { per, all } = countRows(rows);

function totalsBlock(md) {
  const a = md.indexOf(BEGIN);
  const b = md.indexOf(END);
  assert.ok(a >= 0 && b > a, "status-totals markers are missing");
  return md.slice(a + BEGIN.length, b).trim();
}

test("every row has five cells, a known status and one of specs 01 to 15", () => {
  assert.ok(rows.length > 0);
  for (const r of rows) {
    assert.equal(r.cells, 5, `${r.id} has ${r.cells} cells`);
    assert.ok(STATUSES.includes(r.status), `${r.id} has status "${r.status}"`);
  }
  assert.deepEqual(
    per.map((p) => p.spec),
    Array.from({ length: 15 }, (_, i) => String(i + 1).padStart(2, "0")),
  );
  assert.equal(new Set(rows.map((r) => r.id)).size, rows.length, "a task id appears twice");
});

test("(a) the totals written in the table equal the rows counted in the table", () => {
  const block = totalsBlock(tableMd);
  assert.ok(block.includes(overallLine(all)), `table says a different overall line than ${overallLine(all)}`);
  for (const p of per) {
    const line = `| ${p.spec} | ${p.DONE} | ${p.PARTIAL} | ${p.OWNER} | ${p["NOT STARTED"]} | ${p.total} |`;
    assert.ok(block.includes(line), `spec ${p.spec} totals line is not "${line}"`);
  }
  assert.equal(block, renderTotals(rows), "run: node scripts/status-table-totals.mjs --write");
  assert.equal(all.DONE + all.PARTIAL + all.OWNER + all["NOT STARTED"], all.total);
});

for (const [name, file] of [
  ["docs/master-transformation/STATUS.md", STATUS_MD],
  ["PROGRESS.md", PROGRESS_MD],
]) {
  test(`(b) ${name} states the same totals as the table`, () => {
    const md = readFileSync(file, "utf8");
    assert.equal(totalsBlock(md), renderTotals(rows), `run: node scripts/status-table-totals.mjs --write`);
    // No other "Overall: DONE n ..." or "N of M" count may disagree with the table.
    const overall = [...md.matchAll(/Overall: DONE (\d+), PARTIAL (\d+), OWNER (\d+), NOT STARTED (\d+), total (\d+)/g)];
    assert.equal(overall.length, 1, "exactly one Overall line");
    assert.deepEqual(overall[0].slice(1).map(Number), [all.DONE, all.PARTIAL, all.OWNER, all["NOT STARTED"], all.total]);
  });
}

test("(c) a DONE row has evidence in its evidence cell", () => {
  for (const r of rows.filter((x) => x.status === "DONE")) {
    assert.ok(!/^(-|none|n\/a|tbd|todo)?$/i.test(r.evidence), `${r.id} is DONE with an empty evidence cell`);
  }
});

test("a non-DONE row says what is still open", () => {
  for (const r of rows.filter((x) => x.status !== "DONE")) {
    assert.ok(!/^(-|none|n\/a)?$/i.test(r.open), `${r.id} is ${r.status} with nothing in the still-open cell`);
  }
});

test("a parent line is DONE only when every child line is DONE", () => {
  for (const parent of rows.filter((r) => r.status === "DONE")) {
    const kids = rows.filter((k) => k.id.startsWith(`${parent.id}.`) && k.id.split(".").length === parent.id.split(".").length + 1);
    for (const k of kids) assert.equal(k.status, "DONE", `${parent.id} is DONE but ${k.id} is ${k.status}`);
  }
});
