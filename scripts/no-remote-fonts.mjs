// Fails when the root head or CSS loads a font from a remote URL.
import { readFileSync } from "node:fs";

export const REMOTE_FONT = /fonts\.googleapis\.com|fonts\.gstatic\.com|use\.typekit\.net|@import\s+url\(\s*['"]?https?:/i;

export function findRemoteFont(text) {
  return REMOTE_FONT.test(text);
}

export const FILES = ["src/routes/__root.tsx", "src/styles.css", "index.html"];

if (import.meta.url === `file://${process.argv[1]}`) {
  let bad = 0;
  for (const f of FILES) {
    let text;
    try {
      text = readFileSync(new URL(`../${f}`, import.meta.url), "utf8");
    } catch {
      continue;
    }
    if (findRemoteFont(text)) {
      console.error(`Remote font URL found in ${f}`);
      bad = 1;
    }
  }
  process.exit(bad);
}
