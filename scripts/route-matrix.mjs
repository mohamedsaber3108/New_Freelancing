#!/usr/bin/env node
/**
 * Route matrix generator.
 *
 * Reads every file in src/routes, follows its imports into src/features and src/hooks,
 * collects the API paths those hooks/services call, and compares them with the paths the
 * Django backend serves (backend/apps/<app>/urls.py). Writes:
 *   - docs/route-matrix.md          (human table)
 *   - src/navigation/route-status.ts (map used to hide `mock` routes from navigation)
 *
 * Usage: node scripts/route-matrix.mjs          write both files
 *        node scripts/route-matrix.mjs --check  exit 1 if either file is out of date
 *
 * Classes:
 *   real    every API path the page calls exists in the backend, or the page is static content
 *   partial some API paths exist in the backend and some do not
 *   mock    the page calls API paths and none exist in the backend (data comes only from the mock adapter)
 *   hidden  technical or transitional page that is never linked from navigation
 *
 * shortcut: the call graph is a text scan (imports + hook names), not a type-aware analysis.
 * Use OVERRIDES below for any page where the scan is wrong, with a reason.
 */
import { existsSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const SRC = join(ROOT, "src");

/** Manual decisions. Each needs a reason that shows up in the table. */
export const OVERRIDES = {
  "/__root": ["hidden", "Root layout, not a page"],
  "/oauth/google/callback": ["hidden", "OAuth redirect target, never linked"],
  "/sitemap.xml": ["hidden", "Generated XML file"],
  "/og/$kind/$ident": ["hidden", "Generated Open Graph PNG for crawlers"],
  "/forbidden": ["hidden", "Error page"],
  "/maintenance": ["hidden", "Error page"],
  "/offline": ["hidden", "Error page"],
  "/rate-limit": ["hidden", "Error page"],
  "/server-error": ["hidden", "Error page"],
  "/session-expired": ["hidden", "Error page"],
  "/checkout/success": ["hidden", "Reached only after checkout"],
  "/verify-email/sent": ["hidden", "Reached only after sign-up"],
  // Spec 11 req 5: no backend for the feature itself. The page says "Available on request" and its
  // only action (a support request) is served by the backend.
  "/enterprise/sso": ["real", "On request: SSO not built; page offers a support request"],
  "/enterprise/scim": ["real", "On request: SCIM not built; page offers a support request"],
  "/enterprise/compliance": ["real", "On request: compliance not built; page offers a support request"],
  "/enterprise/workforce": ["real", "On request: workforce register not built; page offers a support request"],
  // Booking and recap are served; paying for a consultation is not built yet (booking waits).
  "/experts/$expertId/book": ["partial", "Booking served; consultation payment not built, booking stays unpaid"],
};

const read = (p) => readFileSync(p, "utf8");

function walk(dir) {
  const out = [];
  for (const e of readdirSync(dir, { withFileTypes: true })) {
    const p = join(dir, e.name);
    if (e.isDirectory()) out.push(...walk(p));
    else if (/\.(ts|tsx)$/.test(e.name)) out.push(p);
  }
  return out;
}

/* ---------- backend paths ---------- */
function backendPatterns() {
  const apps = join(ROOT, "backend/apps");
  const pats = new Set();
  for (const app of readdirSync(apps)) {
    const f = join(apps, app, "urls.py");
    if (!existsSync(f)) continue;
    const text = read(f);
    for (const m of text.matchAll(/(?:re_)?path\(\s*r?"([^"]*)"/g)) pats.add(m[1]);
    for (const m of text.matchAll(/router\.register\(\s*"([^"]*)"/g)) {
      pats.add(m[1]);
      pats.add(`${m[1]}/<id>`);
      pats.add(`${m[1]}/<id>/<action>`);
    }
  }
  return [...pats].map((p) => p.replace(/\/$/, "").split("/").map((s) => (s.startsWith("<") ? "*" : s)));
}
const BACKEND = backendPatterns();

/** Paths the backend routes but answers with an empty shell (no data model behind them). */
const STUB_PATHS = ["/org/sections/"];

function backendHas(apiPath) {
  if (STUB_PATHS.some((s) => apiPath.startsWith(s))) return false;
  const segs = apiPath.split("?")[0].replace(/^\//, "").replace(/\/$/, "").split("/").map((s) => (s.includes("${") ? "*" : s));
  return BACKEND.some((pat) => pat.length === segs.length && pat.every((p, i) => p === "*" || segs[i] === "*" || p === segs[i]));
}

/* ---------- services and hooks ---------- */
const PATH_RE = /api(?:Request|List)\b[^(]*\(\s*([`"])([^`"]*)\1/;

function serviceMap() {
  const map = {}; // "freelancerService.overview" -> [paths]
  for (const f of [join(SRC, "services/index.ts"), join(SRC, "services/legal.ts"), join(SRC, "services/staff.ts")]) {
    const text = read(f);
    const blocks = text.split(/^export const (\w+) = \{/m);
    for (let i = 1; i < blocks.length; i += 2) {
      const name = blocks[i];
      const members = blocks[i + 1].split(/^  (\w+):/m);
      for (let j = 1; j < members.length; j += 2) {
        const m = PATH_RE.exec(members[j + 1]);
        if (m) map[`${name}.${members[j]}`] = [m[2]];
      }
    }
  }
  return map;
}
const SERVICES = serviceMap();

function hookMap() {
  const map = {}; // "useEarnings" -> [paths]
  for (const f of walk(join(SRC, "hooks"))) {
    const chunks = read(f).split(/^export (?:const|function) (use\w+)/m);
    for (let i = 1; i < chunks.length; i += 2) {
      const paths = new Set();
      for (const m of chunks[i + 1].matchAll(/(\w+Service)\.(\w+)/g)) (SERVICES[`${m[1]}.${m[2]}`] ?? []).forEach((p) => paths.add(p));
      map[chunks[i]] = [...paths];
    }
  }
  return map;
}
const HOOKS = hookMap();

/* ---------- route -> api paths ---------- */
function resolveImport(from, spec) {
  let base;
  if (spec.startsWith("@/")) base = join(SRC, spec.slice(2));
  else if (spec.startsWith(".")) base = resolve(dirname(from), spec);
  else return null;
  for (const c of [`${base}.ts`, `${base}.tsx`, join(base, "index.ts"), join(base, "index.tsx")]) if (existsSync(c)) return c;
  return null;
}

function closure(file) {
  const seen = new Set();
  const stack = [file];
  while (stack.length) {
    const f = stack.pop();
    if (seen.has(f)) continue;
    seen.add(f);
    for (const m of read(f).matchAll(/from\s+"([^"]+)"/g)) {
      const r = resolveImport(f, m[1]);
      if (!r) continue;
      if (r.startsWith(join(SRC, "features")) || r.startsWith(join(SRC, "routes"))) stack.push(r);
    }
  }
  return [...seen];
}

function apiPathsFor(file) {
  const paths = new Set();
  for (const f of closure(file)) {
    const text = read(f);
    for (const m of text.matchAll(/\buse[A-Z]\w+/g)) (HOOKS[m[0]] ?? []).forEach((p) => paths.add(p));
    for (const m of text.matchAll(/(\w+Service)\.(\w+)/g)) (SERVICES[`${m[1]}.${m[2]}`] ?? []).forEach((p) => paths.add(p));
  }
  return [...paths].sort();
}

/* ---------- classify ---------- */
export function routePath(file) {
  const name = file.replace(/\.tsx?$/, "").replace(/\[\.\]/g, "\u0000");
  const parts = name.split(".").filter((p) => p !== "index").map((p) => p.replace(/\u0000/g, "."));
  return "/" + parts.join("/").replace(/\$(\w+)/g, "$$$1");
}

function classify(path, apis) {
  if (OVERRIDES[path]) return OVERRIDES[path];
  if (apis.length === 0) return ["real", "Static content, no API call"];
  const missing = apis.filter((a) => !backendHas(a));
  if (missing.length === 0) return ["real", "All API paths served by backend"];
  if (missing.length === apis.length) return ["mock", `Backend serves none of (or answers with an empty shell): ${missing.join(", ")}`];
  return ["partial", `No backend for: ${missing.join(", ")}`];
}

export function buildMatrix() {
  const dir = join(SRC, "routes");
  return readdirSync(dir)
    .filter((f) => /\.tsx$/.test(f))
    .sort()
    .map((f) => {
      const path = routePath(f);
      const apis = apiPathsFor(join(dir, f));
      const [status, why] = classify(path, apis);
      return { file: f, path, status, why, apis };
    });
}

function renderMd(rows) {
  const count = (s) => rows.filter((r) => r.status === s).length;
  const lines = [
    "# Route matrix",
    "",
    "Generated by `node scripts/route-matrix.mjs` (do not edit by hand; change `OVERRIDES` in the script).",
    "Navigation hides `mock` routes when the app talks to the real API (see `src/navigation/route-status.ts`). Hidden and mock routes stay reachable by URL.",
    "",
    "- real: every API path the page calls is served by the backend, or the page is static content.",
    "- partial: some of its API paths are served by the backend, some are not.",
    "- mock: it calls API paths and the backend serves none of them; data exists only in the mock adapter.",
    "- hidden: technical or transitional page, never linked from navigation.",
    "",
    "Spec deviation (Spec 14 task 1): the spec reads homepage metrics from `/staff/metrics`. That endpoint is staff-only, so the public homepage reads `/public/homepage-metrics` instead. It returns only counts at or above the minimum sample (30) and the page hides every number below it. The example case studies carry no figures.",
    "",
    `Totals: real ${count("real")}, partial ${count("partial")}, mock ${count("mock")}, hidden ${count("hidden")} (of ${rows.length} files).`,
    "",
    "| Route | File | Status | Reason |",
    "| --- | --- | --- | --- |",
    ...rows.map((r) => `| \`${r.path}\` | \`src/routes/${r.file}\` | ${r.status} | ${r.why.replace(/\|/g, "/")} |`),
    "",
  ];
  return lines.join("\n");
}

function renderTs(rows) {
  const seen = new Set();
  // A layout file shares its path with its index file; the index entry (listed later or earlier) wins by status of the first seen non-layout.
  const body = rows.filter((r) => (seen.has(r.path) ? false : seen.add(r.path))).map((r) => `  "${r.path}": "${r.status}",`).join("\n");
  return `// Generated by scripts/route-matrix.mjs. Do not edit by hand.
// See docs/route-matrix.md for the reason behind each status.
export type RouteStatus = "real" | "partial" | "mock" | "hidden";

export const ROUTE_STATUS: Record<string, RouteStatus> = {
${body}
};
`;
}

export const OUTPUTS = () => {
  const rows = buildMatrix();
  return [
    [join(ROOT, "docs/route-matrix.md"), renderMd(rows)],
    [join(ROOT, "src/navigation/route-status.ts"), renderTs(rows)],
  ];
};

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const check = process.argv.includes("--check");
  let stale = false;
  for (const [file, text] of OUTPUTS()) {
    if (check) {
      if (!existsSync(file) || read(file) !== text) {
        console.error(`out of date: ${file}`);
        stale = true;
      }
    } else writeFileSync(file, text);
  }
  if (check && stale) process.exit(1);
}
