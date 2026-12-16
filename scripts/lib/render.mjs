/**
 * Render a real .tsx module under node without a browser or jsdom.
 * The entry is bundled with rolldown (already installed with vite): the "@/" alias points at src,
 * every package stays external, `import.meta.env` is replaced. The result is plain ESM, so a test
 * can import it and call react-dom/server. Each bundle goes to a throw-away folder inside the repo
 * (it must sit under the repo so packages resolve from node_modules).
 */
import { mkdirSync, rmdirSync, rmSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

import { rolldown } from "rolldown";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const out = resolve(root, ".tmp-render");
let counter = 0;
const written = [];

/**
 * @param {{env?: object, stubs?: Record<string,string>}} options `stubs` maps a package name to a file that replaces it.
 * @param {string} code source of a small virtual entry module; it re-exports what the test needs
 *   with "@/..." imports, so the test and the page share one copy of every store.
 */
export async function loadModule(code, { env = { VITE_USE_REAL_API: "true" }, stubs = {} } = {}) {
  const ID = "\0virtual-entry.tsx";
  const bundle = await rolldown({
    input: ID,
    plugins: [
      {
        name: "virtual-entry",
        resolveId: (id, importer) => (id === ID ? id : importer === ID && id.startsWith("./") ? resolve(root, "src", id) : null),
        load: (id) => (id === ID ? { code, moduleType: "tsx" } : null),
      },
    ],
    platform: "node",
    resolve: { alias: { "@": resolve(root, "src"), ...stubs } },
    external: (id) => !(id in stubs) && !id.startsWith(".") && !id.startsWith("/") && !id.startsWith("@/"),
    transform: { define: { "import.meta.env": JSON.stringify(env) } },
    logLevel: "silent",
  });
  mkdirSync(out, { recursive: true });
  const file = resolve(out, `m${process.pid}-${counter++}.mjs`);
  written.push(file);
  await bundle.write({ file, format: "esm", codeSplitting: false });
  await bundle.close();
  return import(pathToFileURL(file).href);
}

/** Removes only this process's bundles, so tests running side by side do not delete each other's files. */
export function cleanup() {
  for (const file of written) rmSync(file, { force: true });
  try {
    rmdirSync(out);
  } catch {
    // another test process still has files in it
  }
}

/**
 * Source of a helper for virtual entries. zustand reads its server snapshot from the store's
 * initial state, so on the server a plain setState is invisible. `seed` changes both.
 * The browser loads the Arabic dictionary on demand (src/i18n/provider.tsx); a static render
 * cannot wait for that, so the entry loads it first and Arabic renders translate as they do on
 * screen once it has arrived.
 */
export const SEED_SOURCE = `
import { loadArabicPhrases } from "@/i18n/provider";
await loadArabicPhrases();

export function seed(store, patch) {
  Object.assign(store.getInitialState(), patch);
  store.setState(patch);
}
`;
