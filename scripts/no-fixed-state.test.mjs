// Spec 31: a page never shows a state that is typed into the code.
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const ROOT = fileURLToPath(new URL("..", import.meta.url));

function files(dir, ext) {
  return readdirSync(join(ROOT, dir), { recursive: true })
    .filter((f) => ext.some((e) => f.endsWith(e)))
    .filter((f) => !/mocks|api\.gen|migrations/.test(f))
    .map((f) => ({ name: join(dir, f), text: readFileSync(join(ROOT, dir, f), "utf8") }));
}

const app = files("src", [".ts", ".tsx"]);
const api = files("backend/apps", [".py"]);

function assertAbsent(list, pattern, why) {
  const hits = list.filter((f) => pattern.test(f.text)).map((f) => f.name);
  assert.deepEqual(hits, [], why);
}

test("no fixed list of service states", () => {
  assertAbsent(app, /statusServices/, "service states come from /public/status");
});

test("no typed-in client risk", () => {
  assertAbsent(api, /["']clientRisk["']\s*:\s*["']/, "a risk needs a rule and a reason");
});

test("no success message that does not wait for the server", () => {
  assertAbsent(app, /everyone involved has been notified/, "show success after the API answer");
});
