import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

const { makeUppyS3Adapter } = await import("../src/services/uppy-s3-adapter.ts");

function fake(answers) {
  const calls = [];
  const request = async (path, init = {}) => {
    calls.push({ path, method: init.method ?? "GET", body: init.body });
    const answer = answers[path];
    return typeof answer === "function" ? answer() : answer;
  };
  return { calls, request };
}

const file = { name: "a.pdf", size: 10, type: "application/pdf", meta: { scope: "deliverable", contextId: "p1" } };

test("create starts one upload with the file's scope and context, and uses our id as key", async () => {
  const { calls, request } = fake({ "/files/uploads": { id: "f1", backend: "s3" } });
  const out = await makeUppyS3Adapter(request).createMultipartUpload(file);
  assert.deepEqual(out, { uploadId: "f1", key: "f1" });
  assert.deepEqual(calls[0].body, {
    name: "a.pdf", size: 10, mime: "application/pdf", scope: "deliverable", contextId: "p1",
  });
});

test("create refuses the local backend, which has no parts", async () => {
  const { request } = fake({ "/files/uploads": { id: "f1", backend: "local" } });
  await assert.rejects(makeUppyS3Adapter(request).createMultipartUpload(file), /multipart_needs_s3/);
});

test("sign asks for one part number and returns only the url", async () => {
  const { calls, request } = fake({ "/files/uploads/f1/parts/sign": { number: 2, url: "https://s3/x" } });
  const out = await makeUppyS3Adapter(request).signPart(file, { uploadId: "f1", key: "f1", partNumber: 2 });
  assert.deepEqual(out, { url: "https://s3/x" });
  assert.deepEqual(calls[0].body, { number: 2 });
});

test("list maps our parts to the S3 field names Uppy reads", async () => {
  const { request } = fake({ "/files/uploads/f1/parts": { parts: [{ number: 1, etag: '"a"', size: 5 }] } });
  const out = await makeUppyS3Adapter(request).listParts(file, { uploadId: "f1", key: "f1" });
  assert.deepEqual(out, [{ PartNumber: 1, Size: 5, ETag: '"a"' }]);
});

test("complete sends number and etag pairs; abort posts to the abort route", async () => {
  const { calls, request } = fake({ "/files/uploads/f1/complete": { id: "f1" }, "/files/uploads/f1/abort": null });
  const a = makeUppyS3Adapter(request);
  const out = await a.completeMultipartUpload(file, {
    uploadId: "f1", key: "f1", parts: [{ PartNumber: 1, Size: 5, ETag: "e1" }],
  });
  assert.deepEqual(out, { location: "f1" });
  assert.deepEqual(calls[0].body, { parts: [{ number: 1, etag: "e1" }] });
  await a.abortMultipartUpload(file, { uploadId: "f1", key: "f1" });
  assert.equal(calls[1].path, "/files/uploads/f1/abort");
  assert.equal(calls[1].method, "POST");
});

test("the deliverable form and the chat composer upload through the Uppy picker, which uses the files service", () => {
  const read = (p) => readFileSync(new URL(p, import.meta.url), "utf8");
  assert.match(read("../src/features/workspace/milestones-tab.tsx"), /<UppyUploader\s+scope="deliverable"/);
  assert.match(read("../src/features/platform/messaging.tsx"), /<UppyUploader\s+scope="message"/);
  assert.match(read("../src/components/files/uppy-uploader.tsx"), /uploadFile\(/);
});
