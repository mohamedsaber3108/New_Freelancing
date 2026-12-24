// Computes the status totals from the rows of docs/release/SPEC_STATUS_TABLE.md and writes them
// between the status-totals markers of the table, docs/master-transformation/STATUS.md and
// PROGRESS.md. Nobody types a total by hand: run `node scripts/status-table-totals.mjs --write`
// after changing a row. Imports only node: built-ins.
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

export const STATUSES = ["DONE", "PARTIAL", "OWNER", "NOT STARTED"];
export const BEGIN = "<!-- status-totals:begin -->";
export const END = "<!-- status-totals:end -->";

const root = new URL("../", import.meta.url);
export const TABLE = fileURLToPath(new URL("docs/release/SPEC_STATUS_TABLE.md", root));
export const STATUS_MD = fileURLToPath(new URL("docs/master-transformation/STATUS.md", root));
export const PROGRESS_MD = fileURLToPath(new URL("PROGRESS.md", root));

// A task row looks like: | 06.3b | name | DONE | evidence | still open |
export function parseRows(md) {
  const rows = [];
  for (const line of md.split("\n")) {
    const m = /^\| (\d\d)\.(\S+) \| (.*) \|$/.exec(line);
    if (!m) continue;
    const cells = `${m[1]}.${m[2]} | ${m[3]}`.split(" | ").map((c) => c.trim());
    rows.push({ spec: m[1], id: cells[0], name: cells[1], status: cells[2], evidence: cells[3], open: cells[4], cells: cells.length });
  }
  return rows;
}

export function countRows(rows) {
  const specs = [...new Set(rows.map((r) => r.spec))].sort();
  const per = specs.map((spec) => {
    const mine = rows.filter((r) => r.spec === spec);
    const c = Object.fromEntries(STATUSES.map((s) => [s, mine.filter((r) => r.status === s).length]));
    return { spec, ...c, total: mine.length };
  });
  const all = { spec: "All", total: rows.length, ...Object.fromEntries(STATUSES.map((s) => [s, per.reduce((n, p) => n + p[s], 0)])) };
  return { per, all };
}

export function overallLine(all) {
  return `Overall: DONE ${all.DONE}, PARTIAL ${all.PARTIAL}, OWNER ${all.OWNER}, NOT STARTED ${all["NOT STARTED"]}, total ${all.total}.`;
}

export function renderTotals(rows) {
  const { per, all } = countRows(rows);
  const line = (p) => `| ${p.spec} | ${p.DONE} | ${p.PARTIAL} | ${p.OWNER} | ${p["NOT STARTED"]} | ${p.total} |`;
  return [
    "| Spec | DONE | PARTIAL | OWNER | NOT STARTED | Total lines |",
    "|---|---|---|---|---|---|",
    ...per.map(line),
    line(all),
    "",
    overallLine(all),
  ].join("\n");
}

export function replaceBlock(md, block) {
  const a = md.indexOf(BEGIN);
  const b = md.indexOf(END);
  if (a < 0 || b < a) throw new Error("status-totals markers not found");
  return `${md.slice(0, a + BEGIN.length)}\n${block}\n${md.slice(b)}`;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const rows = parseRows(readFileSync(TABLE, "utf8"));
  const block = renderTotals(rows);
  if (process.argv.includes("--write")) {
    for (const f of [TABLE, STATUS_MD, PROGRESS_MD]) writeFileSync(f, replaceBlock(readFileSync(f, "utf8"), block));
    console.log(`written to 3 files, ${rows.length} rows`);
  }
  console.log(block);
}
