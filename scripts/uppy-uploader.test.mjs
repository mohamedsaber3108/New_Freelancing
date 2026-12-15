import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

// Needs a Node with type stripping (22.6+ with --experimental-strip-types, or 23.6+).
const { maxBytesFor, uploadedIds } = await import("../src/lib/uppy-config.ts");

const read = (p) => readFileSync(new URL(`../${p}`, import.meta.url), "utf8");
const MB = 1024 * 1024;

test("client size limits follow the server policy per scope", () => {
  assert.equal(maxBytesFor("deliverable"), 2048 * MB);
  assert.equal(maxBytesFor("portfolio"), 20 * MB);
  assert.equal(maxBytesFor("message"), 100 * MB);
  assert.equal(maxBytesFor("document"), 100 * MB);
});

test("uploaded ids come from uploadURL and failed rows are skipped", () => {
  assert.deepEqual(
    uploadedIds([{ name: "a.pdf", uploadURL: "f1" }, { name: "b.png", uploadURL: null }, { name: "c.png" }]),
    [{ id: "f1", name: "a.pdf" }],
  );
  assert.deepEqual(uploadedIds(undefined), []);
});

test("the three upload places use the Uppy picker with their scope", () => {
  assert.match(read("src/features/workspace/milestones-tab.tsx"), /<UppyUploader\s+scope="deliverable"/);
  assert.match(read("src/routes/freelancer.portfolio.tsx"), /<UppyUploader\s+scope="portfolio"/);
  assert.match(read("src/features/platform/messaging.tsx"), /<UppyUploader\s+scope="message"/);
});

test("the picker sends bytes through uploadFile and loads Uppy only when mounted", () => {
  const source = read("src/components/files/uppy-uploader.tsx");
  assert.match(source, /uploadFile\(/);
  assert.match(source, /import\("@uppy\/core"\)/);
  assert.doesNotMatch(source, /^import .* from "@uppy\//m);
  assert.match(source, /ar_SA/);
});

test("the Arabic strings for the picker exist", () => {
  assert.match(read("src/i18n/phrases.ts"), /"Upload images": "/);
  assert.match(read("src/i18n/workspace.ts"), /chooseFiles: "اختيار الملفات"/);
});
