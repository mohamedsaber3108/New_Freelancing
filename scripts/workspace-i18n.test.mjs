import assert from "node:assert/strict";
import { test } from "node:test";

// Needs a Node with type stripping (22.6+ with --experimental-strip-types, or 23.6+).
const { wsText } = await import("../src/i18n/workspace.ts");

test("workspace text: Arabic has exactly the keys of English and no empty value", () => {
  const en = Object.keys(wsText.en).sort();
  const ar = Object.keys(wsText.ar).sort();
  assert.deepEqual(en.filter((k) => !ar.includes(k)), [], "in en, missing in ar");
  assert.deepEqual(ar.filter((k) => !en.includes(k)), [], "in ar, missing in en");
  for (const lang of ["en", "ar"]) {
    const empty = Object.entries(wsText[lang]).filter(([, v]) => !String(v).trim());
    assert.deepEqual(empty, [], `${lang} has empty values`);
  }
});

test("workspace text: Arabic values contain Arabic letters unless they are a brand or code", () => {
  const keep = new Set(["contentHash"]); // holds "SHA-256" next to Arabic words, still Arabic
  const latinOnly = Object.entries(wsText.ar).filter(
    ([k, v]) => !keep.has(k) && !/[\u0600-\u06FF]/.test(v),
  );
  assert.deepEqual(latinOnly, []);
});
