import assert from "node:assert/strict";
import { test } from "node:test";

// Needs a Node with type stripping (22.6+ with --experimental-strip-types, or 23.6+).
const { createRealtime, backoffDelay, CLOSE_UNAUTHENTICATED } = await import("../src/lib/realtime.ts");

class FakeSocket {
  static all = [];
  readyState = 0;
  sent = [];
  constructor(url) {
    this.url = url;
    FakeSocket.all.push(this);
  }
  send(data) {
    this.sent.push(JSON.parse(data));
  }
  close(code) {
    this.readyState = 3;
    this.onclose?.({ code: code ?? 1000 });
  }
  open() {
    this.readyState = 1;
    this.onopen?.();
  }
  receive(obj) {
    this.onmessage?.({ data: JSON.stringify(obj) });
  }
  drop(code = 1006) {
    this.readyState = 3;
    this.onclose?.({ code });
  }
}

function make(overrides = {}) {
  FakeSocket.all = [];
  const timers = [];
  let token = "t1";
  const rt = createRealtime({
    url: () => "wss://x.test/ws/",
    getToken: () => token,
    refreshToken: async () => {
      token = "t2";
      return token;
    },
    createSocket: (url) => new FakeSocket(url),
    setTimer: (fn, ms) => {
      timers.push({ fn, ms });
      return timers.length - 1;
    },
    clearTimer: () => {},
    random: () => 1,
    ...overrides,
  });
  return { rt, timers, setToken: (t) => (token = t) };
}

const last = () => FakeSocket.all[FakeSocket.all.length - 1];

test("backoff doubles, is capped at 30 s and has jitter between 50% and 100%", () => {
  assert.equal(backoffDelay(0, () => 1), 500);
  assert.equal(backoffDelay(1, () => 1), 1000);
  assert.equal(backoffDelay(3, () => 1), 4000);
  assert.equal(backoffDelay(20, () => 1), 30000);
  assert.equal(backoffDelay(2, () => 0), 1000);
});

test("the token goes in the first frame, never in the URL", () => {
  const { rt } = make();
  rt.connect();
  last().open();
  assert.equal(last().url, "wss://x.test/ws/");
  assert.deepEqual(last().sent[0], { type: "auth", token: "t1" });
});

test("does not connect without a token", () => {
  const { rt } = make({ getToken: () => null });
  rt.connect();
  assert.equal(FakeSocket.all.length, 0);
});

test("subscriptions are shared, counted and re-sent after a reconnect, which emits resync", () => {
  const { rt, timers } = make();
  const seen = [];
  rt.on("resync", () => seen.push("resync"));
  rt.connect();
  last().open();
  last().receive({ type: "auth.ok", user_id: "u-1" });
  assert.equal(rt.getSelfId(), "u-1");
  const a = rt.subscribe("c1");
  const b = rt.subscribe("c1");
  assert.equal(last().sent.filter((f) => f.type === "subscribe").length, 1);
  a();
  assert.equal(last().sent.some((f) => f.type === "unsubscribe"), false); // b still listens
  b();
  assert.equal(last().sent.some((f) => f.type === "unsubscribe"), true);
  rt.subscribe("c2");
  assert.deepEqual(seen, []); // first connect is not a resync

  last().drop();
  assert.equal(timers.length, 1);
  assert.equal(timers[0].ms, 500);
  timers[0].fn();
  last().open();
  last().receive({ type: "auth.ok", user_id: "u-1" });
  assert.deepEqual(last().sent.filter((f) => f.type === "subscribe"), [
    { type: "subscribe", conversation_id: "c2" },
  ]);
  assert.deepEqual(seen, ["resync"]);
});

test("backoff grows across failed attempts and resets after auth.ok", () => {
  const { rt, timers } = make();
  rt.connect();
  last().drop();
  timers.at(-1).fn();
  last().drop();
  timers.at(-1).fn();
  last().drop();
  assert.deepEqual(timers.map((t) => t.ms), [500, 1000, 2000]);
  timers.at(-1).fn();
  last().open();
  last().receive({ type: "auth.ok", user_id: "u" });
  last().drop();
  assert.equal(timers.at(-1).ms, 500);
});

test("auth.expired refreshes the token and re-authenticates on the same socket", async () => {
  const { rt } = make();
  rt.connect();
  last().open();
  last().receive({ type: "auth.ok", user_id: "u" });
  last().receive({ type: "auth.expired" });
  await new Promise((r) => setImmediate(r));
  assert.deepEqual(last().sent.at(-1), { type: "auth", token: "t2" });
  assert.equal(FakeSocket.all.length, 1);
});

test("a refused token refreshes once; a second refusal stops reconnecting", async () => {
  let refreshed = 0;
  const { rt, timers } = make({
    refreshToken: async () => {
      refreshed += 1;
      return refreshed === 1 ? "t2" : null;
    },
  });
  rt.connect();
  last().open();
  last().drop(CLOSE_UNAUTHENTICATED);
  await new Promise((r) => setImmediate(r));
  assert.equal(FakeSocket.all.length, 2); // retried with the refreshed token
  last().open();
  last().drop(CLOSE_UNAUTHENTICATED);
  await new Promise((r) => setImmediate(r));
  assert.equal(rt.getStatus(), "idle");
  assert.equal(timers.length, 0);
});

test("events reach typed and wildcard listeners; bad frames are ignored", () => {
  const { rt } = make();
  const got = [];
  rt.on("message.new", (e) => got.push(["typed", e.conversation_id]));
  rt.on("*", (e) => got.push(["any", e.type]));
  rt.connect();
  last().open();
  last().onmessage({ data: "not json" });
  last().receive({ type: "message.new", conversation_id: "c1" });
  assert.deepEqual(got, [
    ["typed", "c1"],
    ["any", "message.new"],
  ]);
});

test("disconnect stops reconnecting and closes the socket", () => {
  const { rt, timers } = make();
  rt.connect();
  last().open();
  const ws = last();
  rt.disconnect();
  assert.equal(ws.readyState, 3);
  assert.equal(rt.getStatus(), "idle");
  assert.equal(timers.length, 0);
});
