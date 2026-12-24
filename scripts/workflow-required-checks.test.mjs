// The checks listed in the branch protection of `main` must start on EVERY pull request.
// A required check whose workflow has a `paths` filter never starts on a PR that does not touch
// those paths. GitHub then shows it as "Expected - waiting" and the PR can never be merged.
// This test reads the workflow text (no YAML library needed) and fails if a path filter, a
// branches filter or an ignore filter is put on the pull_request trigger of a required workflow.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

const REQUIRED_WORKFLOWS = ["backend-ci.yml", "frontend-ci.yml", "e2e-ci.yml"];

/** The lines that belong to the `pull_request:` key of the top-level `on:` block. */
function pullRequestBlock(text) {
  const lines = text.split("\n");
  const on = lines.findIndex((l) => /^on:\s*$/.test(l));
  assert.ok(on >= 0, "workflow has a top-level `on:` block");
  const block = [];
  let inPr = false;
  for (const line of lines.slice(on + 1)) {
    if (/^\S/.test(line)) break; // next top-level key ends `on:`
    if (/^ {2}pull_request:/.test(line)) {
      inPr = true;
      block.push(line);
      continue;
    }
    if (inPr && /^ {2}\S/.test(line)) break; // next trigger ends pull_request
    if (inPr) block.push(line);
  }
  return { found: inPr, block };
}

for (const name of REQUIRED_WORKFLOWS) {
  test(`${name}: pull_request has no paths or branches filter`, () => {
    const text = readFileSync(new URL(`../.github/workflows/${name}`, import.meta.url), "utf8");
    const { found, block } = pullRequestBlock(text);
    assert.ok(found, `${name} runs on pull_request`);
    const filters = block.filter((l) => /^\s+(paths|paths-ignore|branches|branches-ignore|tags):/.test(l));
    assert.deepEqual(filters, [], `${name} must start on every pull request: ${filters.join(" | ")}`);
  });
}

test("the parser sees a filter when there is one", () => {
  const sample = ["on:", "  push:", "    branches: [main]", "  pull_request:", "    paths:", '      - "a/**"', "jobs:", "  x:"].join("\n");
  const { found, block } = pullRequestBlock(sample);
  assert.ok(found);
  assert.equal(block.filter((l) => /^\s+paths:/.test(l)).length, 1);
});
