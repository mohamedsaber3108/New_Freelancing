import assert from "node:assert/strict";
import { test } from "node:test";

import { ESLint } from "eslint";

const eslint = new ESLint({ cwd: new URL("..", import.meta.url).pathname });

async function rules(code, filePath = "src/routes/example.tsx") {
  const [result] = await eslint.lintText(code, { filePath });
  return result.messages.map((m) => m.ruleId).filter((id) => id?.startsWith("usam/"));
}

test("raw hex colours are flagged in app code", async () => {
  assert.deepEqual(await rules(`export const a = <div style={{ color: "#14b8a6" }} />;`), ["usam/no-raw-hex"]);
  assert.deepEqual(await rules("export const b = `bg-[#fff] p-2`;"), ["usam/no-raw-hex"]);
});

test("physical left/right classes are flagged, including variants and negatives", async () => {
  for (const cls of ["ml-2", "mr-4", "pl-3", "pr-1", "left-0", "right-2", "text-left", "text-right", "md:ml-2", "-left-1"]) {
    assert.deepEqual(await rules(`export const a = <div className="${cls}" />;`), ["usam/no-physical-direction"], cls);
  }
});

test("logical classes and look-alikes are not flagged", async () => {
  for (const cls of ["ms-2", "me-4", "ps-3", "pe-1", "start-0", "end-2", "text-start", "text-end", "scroll-ml-2", "border-l", "text-leftover"]) {
    assert.deepEqual(await rules(`export const a = <div className="${cls}" />;`), [], cls);
  }
});

test("shadcn primitives are exempt from the physical-direction rule only", async () => {
  assert.deepEqual(await rules(`export const a = <div className="left-[50%]" />;`, "src/components/ui/dialog.tsx"), []);
  assert.deepEqual(await rules(`export const a = "#fff";`, "src/components/ui/dialog.tsx"), ["usam/no-raw-hex"]);
});
