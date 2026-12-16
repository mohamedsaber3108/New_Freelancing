// Helpers for the gap-closing node tests (specs 09 to 12). Plain text scans: the page sources
// import React and path aliases, so node cannot load them; these checks read the source text.
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";

const ROOT = new URL("../..", import.meta.url).pathname;
export const read = (rel) => readFileSync(join(ROOT, rel), "utf8");
export const exists = (rel) => {
  try {
    readFileSync(join(ROOT, rel));
    return true;
  } catch {
    return false;
  }
};
export const list = (rel) => readdirSync(join(ROOT, rel));

/** Admin message keys defined in each language, read from every file merged into adminMessages. */
export function adminKeys() {
  const files = ["src/i18n/admin.ts", ...list("src/i18n").filter((f) => /^admin-.*\.ts$/.test(f)).map((f) => `src/i18n/${f}`)];
  const all = new Set();
  for (const f of files) for (const m of read(f).matchAll(/^\s*"(admin\.[^"]+)":/gm)) all.add(m[1]);
  return all;
}

/** Literal keys used as t("admin.x") in a source file. */
export function usedAdminKeys(rel) {
  return [...read(rel).matchAll(/\bt\(\s*"(admin\.[^"]+)"\s*\)/g)].map((m) => m[1]);
}

/** Keys the source builds from a prefix: t(`admin.fraud.${x}`) or codeLabel(t, "admin.x", ..). */
export function prefixes(rel) {
  const text = read(rel);
  const out = new Set();
  for (const m of text.matchAll(/t\(\s*`(admin\.[a-zA-Z.]*?)\$\{/g)) out.add(m[1]);
  for (const m of text.matchAll(/codeLabel\(\s*t,\s*"(admin\.[^"]+)"/g)) out.add(`${m[1]}.`);
  return [...out];
}

/** Both languages from one `export const xEn = {...}` / `xAr` module with no imports. */
export async function twoLanguage(rel, enName, arName) {
  const mod = await import(`../../${rel}`);
  return { en: mod[enName], ar: mod[arName] };
}
