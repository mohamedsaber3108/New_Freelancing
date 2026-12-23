import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

// Needs a Node with type stripping (22.6+ with --experimental-strip-types, or 23.6+).
const { callsEnabled, connectionFrom, everyoneAgreed } = await import("../src/lib/calls-config.ts");

const read = (p) => readFileSync(new URL(`../${p}`, import.meta.url), "utf8");

test("calls are off unless the build says true", () => {
  assert.equal(callsEnabled(undefined), false);
  assert.equal(callsEnabled({}), false);
  assert.equal(callsEnabled({ VITE_CALLS_ENABLED: "false" }), false);
  assert.equal(callsEnabled({ VITE_CALLS_ENABLED: "1" }), false);
  assert.equal(callsEnabled({ VITE_CALLS_ENABLED: " True " }), true);
});

test("connection details need both the url and the token", () => {
  assert.deepEqual(connectionFrom({ token: "t", url: "wss://x.example.test" }), { url: "wss://x.example.test", token: "t" });
  assert.equal(connectionFrom({ token: "t" }), null);
  assert.equal(connectionFrom({ url: "wss://x.example.test" }), null);
  assert.equal(connectionFrom(null), null);
});

test("recording needs every member to agree", () => {
  assert.equal(everyoneAgreed({ agreed: 2, of: 2 }), true);
  assert.equal(everyoneAgreed({ agreed: 1, of: 2 }), false);
  assert.equal(everyoneAgreed({ agreed: 0, of: 0 }), false);
  assert.equal(everyoneAgreed(undefined), false);
});

test("the panel is gated by the flag, loads livekit lazily and talks to the existing endpoints", () => {
  const panel = read("src/features/calls/call-panel.tsx");
  assert.match(panel, /if \(!callsEnabled\(/);
  assert.match(panel, /import\("livekit-client"\)/);
  assert.doesNotMatch(panel, /^import .* from "livekit-client"/m);
  const service = read("src/services/calls.ts");
  for (const path of ["/calls/rooms\"", "/token`", "/consent`", "/end`"]) assert.ok(service.includes(path), path);
  assert.match(read("src/features/platform/messaging.tsx"), /<CallPanel conversationId=\{id\}/);
});

test("the call strings have Arabic text", () => {
  const phrases = read("src/i18n/phrases.ts");
  for (const key of ["Start video call", "Join call", "Leave call", "Mute", "Unmute", "Could not start the call. Try again."]) {
    assert.ok(phrases.includes(`"${key}":`), key);
  }
});
