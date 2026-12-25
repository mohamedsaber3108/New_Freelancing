import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";

// Needs a Node with type stripping (22.6+ with --experimental-strip-types, or 23.6+).
const { phrasesAr } = await import("../src/i18n/phrases.ts");
const { phrasesAppAr } = await import("../src/i18n/phrases-app.ts");
const allPhrases = { ...phrasesAppAr, ...phrasesAr };
const { messages } = await import("../src/i18n/messages.ts");
const { glossary, term } = await import("../src/i18n/glossary.ts");

const SRC = new URL("../src", import.meta.url).pathname;

function walk(dir) {
  return readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    const p = join(dir, e.name);
    if (e.isDirectory()) return e.name === "mocks" ? [] : walk(p);
    return /\.tsx?$/.test(e.name) && !p.endsWith("routeTree.gen.ts") ? [p] : [];
  });
}

/** tr("literal") calls. Template literals with ${} and non-literal arguments cannot be checked statically. */
const TR_CALL = /(?<![\w.])tr\(\s*(["'`])((?:\\.|(?!\1)[^\\])*)\1/g;
const normalize = (s) => s.replace(/\\(["'`\\])/g, "$1").replace(/\s+/g, " ").trim();

export function trLiterals(file) {
  const out = [];
  const text = readFileSync(file, "utf8");
  for (const m of text.matchAll(TR_CALL)) {
    if (m[1] === "`" && m[2].includes("${")) continue;
    out.push(normalize(m[2]));
  }
  return out;
}

const known = (s) => (allPhrases[s] ?? allPhrases[normalize(s)]) !== undefined;
const files = walk(SRC);
const rel = (f) => `src/${f.slice(SRC.length + 1)}`;

test("every tr() literal in src has an Arabic phrase", () => {
  const missing = [];
  for (const f of files) {
    if (rel(f).startsWith("src/i18n/")) continue; // phrases.ts mentions tr() in comments
    for (const lit of trLiterals(f)) if (!known(lit)) missing.push(`${rel(f)}: ${JSON.stringify(lit)}`);
  }
  assert.deepEqual(missing, [], `Add these to src/i18n/phrases.ts:\n${missing.join("\n")}`);
});

test("no phrase has an empty Arabic value", () => {
  const empty = Object.entries(allPhrases).filter(([, v]) => !String(v).trim()).map(([k]) => k);
  assert.deepEqual(empty, []);
});

test("typed messages: en and ar have the same keys", () => {
  const en = Object.keys(messages.en).sort();
  const ar = Object.keys(messages.ar).sort();
  assert.deepEqual(en.filter((k) => !ar.includes(k)), [], "in en, missing in ar");
  assert.deepEqual(ar.filter((k) => !en.includes(k)), [], "in ar, missing in en");
});

test("glossary covers escrow, milestone, proposal, contract, dispute in English and Arabic", () => {
  for (const key of ["escrow", "milestone", "proposal", "contract", "dispute"]) {
    for (const locale of ["en", "ar"]) {
      for (const form of ["singular", "plural"]) assert.ok(term(locale, key, form).trim(), `${key}.${locale}.${form}`);
    }
  }
  assert.equal(Object.keys(glossary).length, 5);
});

test("glossary Arabic agrees with the wording phrases.ts already uses", () => {
  assert.equal(phrasesAr["Contracts"], glossary.contract.ar.plural); // العقود
  assert.equal(phrasesAr["Proposals"], glossary.proposal.ar.plural); // العروض
  assert.ok(phrasesAr["Verification, escrow and disputes"].includes(glossary.dispute.ar.plural));
  assert.ok(phrasesAr["Verification, escrow and disputes"].includes(glossary.escrow.ar.singular));
});
