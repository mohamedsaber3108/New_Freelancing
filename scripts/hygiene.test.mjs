import assert from "node:assert/strict";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";

// Spec 02 repository hygiene (tasks 2.1, 4, 5). Plain file checks, no build needed.
const root = new URL("..", import.meta.url).pathname;
const pkg = JSON.parse(readFileSync(join(root, "package.json"), "utf8"));

function walk(dir, out = []) {
  for (const name of readdirSync(dir)) {
    const full = join(dir, name);
    if (statSync(full).isDirectory()) walk(full, out);
    else out.push(full);
  }
  return out;
}
const srcFiles = walk(join(root, "src")).filter((f) => /\.(ts|tsx)$/.test(f));

test("three.js packages are not dependencies and nothing in src imports them", () => {
  const all = Object.keys({ ...pkg.dependencies, ...pkg.devDependencies });
  const banned = all.filter((n) => n === "three" || n === "@types/three" || n.startsWith("@react-three/"));
  assert.deepEqual(banned, []);
  const importing = srcFiles.filter((f) =>
    /from\s+["'](three|@react-three\/[^"']+)["']/.test(readFileSync(f, "utf8")),
  );
  assert.deepEqual(importing, []);
});

// DEPLOY.md and PROGRESS.md are owner-requested root files (owner order 2026-12-15).
test("only README, GO_LIVE, PROJECT_STATUS, DEPLOY and PROGRESS stay as markdown at the repo root", () => {
  const md = readdirSync(root).filter((f) => f.endsWith(".md")).sort();
  assert.deepEqual(md, ["DEPLOY.md", "GO_LIVE.md", "PROGRESS.md", "PROJECT_STATUS.md", "README.md"]);
});

test("no placeholder links (href=\"#\") and no Lovable social handle in src", () => {
  const placeholders = srcFiles.filter((f) => /href=["']#["']/.test(readFileSync(f, "utf8")));
  assert.deepEqual(placeholders, []);
  const handles = srcFiles.filter((f) => /twitter:site|@Lovable/i.test(readFileSync(f, "utf8")));
  assert.deepEqual(handles, []);
});

test("docs/dependencies.md lists every runtime dependency of package.json", () => {
  const doc = readFileSync(join(root, "docs", "dependencies.md"), "utf8");
  const missing = Object.keys(pkg.dependencies).filter((n) => !doc.includes(`| ${n} |`));
  assert.deepEqual(missing, []);
});

test("both Dockerfiles run as a non-root user, have a HEALTHCHECK and a pinned major base tag", () => {
  for (const file of ["backend/Dockerfile", "Dockerfile.frontend"]) {
    const text = readFileSync(join(root, file), "utf8");
    assert.match(text, /^USER appuser$/m, `${file} user`);
    assert.match(text, /^HEALTHCHECK /m, `${file} healthcheck`);
    for (const m of text.matchAll(/^FROM\s+(\S+)/gm)) {
      assert.match(m[1], /^(python:3\.12|node:22)[-\w.]*(@sha256:[0-9a-f]{64})?$|^base$|^build$/, `${file} base ${m[1]}`);
    }
  }
});
