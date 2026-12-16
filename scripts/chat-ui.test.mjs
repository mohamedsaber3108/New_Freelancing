import assert from "node:assert/strict";
import { after, before, beforeEach, test } from "node:test";

import { SEED_SOURCE, cleanup, loadModule } from "./lib/render.mjs";

// Spec 07 task 5: the chat UI. No browser and no jsdom (neither is installed):
//  - the bubble and the typing line are real components rendered with react-dom/server;
//  - send, edit and delete run the real mutation options (the ones the hooks use) on a real
//    QueryClient with a fake fetch, so the optimistic copy, its replacement and its rollback are real;
//  - typing and read receipts run the real functions the hooks call, with fake timers.
// What is NOT covered: a click in a real browser (the bubble's Edit and Delete buttons are checked
// as rendered, and their mutations are run directly).
const STUBS = { "@tanstack/react-router": new URL("./lib/stub-router.mjs", import.meta.url).pathname };

let m;
let fetchImpl;
before(async () => {
  m = await loadModule(
    SEED_SOURCE +
      `
    import { createElement } from "react";
    import { renderToStaticMarkup } from "react-dom/server";
    import { MutationObserver, QueryClient, QueryClientProvider } from "@tanstack/react-query";
    import { MessageBubble, TypingIndicator } from "@/features/platform/messaging";
    import { I18nProvider } from "@/i18n/provider";
    import { usePreferencesStore } from "@/stores/preferences-store";
    import { deleteMessageOptions, editMessageOptions, platformKeys, sendMessageOptions } from "@/hooks/use-platform";
    import {
      createTypingSender, createTypingWatcher, markMyMessagesRead, newestUnreadFromOthers, upsertMessage,
    } from "@/hooks/use-realtime";
    export {
      MutationObserver, QueryClient, platformKeys, sendMessageOptions, editMessageOptions, deleteMessageOptions,
      createTypingSender, createTypingWatcher, markMyMessagesRead, newestUnreadFromOthers, upsertMessage,
    };

    const noop = () => {};
    export function bubble(message, { locale = "en", quoted } = {}) {
      seed(usePreferencesStore, { locale });
      return renderToStaticMarkup(createElement(I18nProvider, null,
        createElement(MessageBubble, { message, quoted, onReply: noop, onEdit: async () => {}, onDelete: async () => {} })));
    }
    export function typing(active, locale = "en") {
      seed(usePreferencesStore, { locale });
      return renderToStaticMarkup(createElement(I18nProvider, null, createElement(TypingIndicator, { active })));
    }
  `,
    { stubs: STUBS },
  );
  globalThis.window = { location: { origin: "https://site.test", pathname: "/", search: "" } };
  globalThis.fetch = (url, init) => fetchImpl(new URL(String(url)).pathname, init ?? {});
});
after(() => {
  delete globalThis.window;
  cleanup();
});

const json = (status, body) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
const tick = () => new Promise((r) => setTimeout(r, 0));
const msg = (over = {}) => ({
  id: "m1",
  author: "Sara",
  authorRole: "Client",
  at: new Date().toISOString(),
  body: "Hello there",
  mine: false,
  seq: 1,
  ...over,
});
const thread = (messages) => ({ conversation: { id: "c1", title: "T", participants: [] }, messages });
const cached = (qc) => qc.getQueryData(m.platformKeys.thread("c1")).messages;

// ── the bubble: sending, sent, seen, edit, delete ──────────────────────────────────────────────
test("my pending message says Sending… and offers no Edit, Delete or Reply", () => {
  const html = m.bubble(msg({ id: "pending-1", mine: true, pending: true, seq: undefined }));
  assert.ok(html.includes("Sending…"));
  assert.ok(!html.includes(">Edit<") && !html.includes(">Delete<") && !html.includes(">Reply<"));
  assert.ok(html.includes("opacity-70"), "dimmed while in flight");
});

test("read receipts: my message is Sent until the other side has seen it, then Seen", () => {
  const sent = m.bubble(msg({ mine: true, seq: 2 }));
  const seen = m.bubble(msg({ mine: true, seq: 2, read: true }));
  assert.ok(sent.includes(">Sent<") && !sent.includes(">Seen<"));
  assert.ok(seen.includes(">Seen<") && !seen.includes(">Sent<"));
});

test("someone else's message shows no receipt", () => {
  const html = m.bubble(msg());
  assert.ok(!html.includes(">Sent<") && !html.includes(">Seen<") && !html.includes("Sending…"));
  assert.ok(html.includes(">Reply<"));
});

test("my recent text message can be edited and deleted", () => {
  const html = m.bubble(msg({ mine: true, seq: 3 }));
  assert.ok(html.includes(">Edit<") && html.includes(">Delete<"));
});

test("edit stops after 15 minutes; delete stays", () => {
  const old = new Date(Date.now() - 16 * 60 * 1000).toISOString();
  const html = m.bubble(msg({ mine: true, seq: 3, at: old }));
  assert.ok(!html.includes(">Edit<"));
  assert.ok(html.includes(">Delete<"));
});

test("a file message cannot be edited, and nobody can edit someone else's message", () => {
  assert.ok(!m.bubble(msg({ mine: true, seq: 3, kind: "file" })).includes(">Edit<"));
  const theirs = m.bubble(msg());
  assert.ok(!theirs.includes(">Edit<") && !theirs.includes(">Delete<"));
});

test("an edited message says Edited; a deleted one shows a placeholder and no body or actions", () => {
  assert.ok(m.bubble(msg({ mine: true, seq: 3, editedAt: new Date().toISOString() })).includes("Edited"));
  const gone = m.bubble(msg({ mine: true, seq: 3, deleted: true, body: "secret text" }));
  assert.ok(gone.includes("This message was deleted"));
  assert.ok(!gone.includes("secret text") && !gone.includes(">Edit<") && !gone.includes(">Delete<") && !gone.includes(">Reply<"));
});

test("a reply shows the quoted text, or the deleted placeholder when the original is gone", () => {
  const reply = msg({ id: "m2", seq: 4, replyTo: "m1" });
  assert.ok(m.bubble(reply, { quoted: msg({ body: "the original" }) }).includes("the original"));
  const html = m.bubble(reply, { quoted: msg({ deleted: true, body: "classified-text" }) });
  assert.ok(html.includes("This message was deleted") && !html.includes("classified-text"));
});

test("Arabic: receipts, edited and deleted labels", () => {
  assert.ok(m.bubble(msg({ mine: true, read: true }), { locale: "ar" }).includes("تمت القراءة"));
  assert.ok(m.bubble(msg({ mine: true, pending: true, seq: undefined }), { locale: "ar" }).includes("جارٍ الإرسال…"));
  assert.ok(m.bubble(msg({ mine: true, deleted: true }), { locale: "ar" }).includes("تم حذف هذه الرسالة"));
});

// ── typing indicator ─────────────────────────────────────────────────────────────────────────────
test("typing line: shown only while someone types, in both languages", () => {
  assert.equal(m.typing(false), "");
  assert.ok(m.typing(true).includes("Typing…") && m.typing(true).includes('role="status"'));
  assert.ok(m.typing(true, "ar").includes("يكتب الآن…"));
});

function fakeTimers() {
  const pending = new Map();
  let next = 1;
  return {
    set: (fn, ms) => (pending.set(next, { fn, ms }), next++),
    clear: (h) => void pending.delete(h),
    pending,
    fire: (ms) => {
      for (const [id, t] of [...pending]) if (t.ms === ms) (pending.delete(id), t.fn());
    },
  };
}

test("typing watcher: on at the event, off after 5 seconds, off at once on 'stopped', other chats ignored", () => {
  const t = fakeTimers();
  const states = [];
  const w = m.createTypingWatcher("c1", (on) => states.push(on), t);
  w.handle({ conversation_id: "c2", typing: true });
  assert.deepEqual(states, [], "another conversation");
  w.handle({ conversation_id: "c1", typing: true });
  assert.deepEqual(states, [true]);
  t.fire(5000);
  assert.deepEqual(states, [true, false], "a lost 'stopped' event does not leave the line on");
  w.handle({ conversation_id: "c1", typing: true });
  w.handle({ conversation_id: "c1", typing: false });
  assert.deepEqual(states, [true, false, true, false]);
  assert.equal(t.pending.size, 0, "the timer is cleared");
});

test("typing sender: at most one 'typing' per 3 seconds, a stop is sent at once, a pause stops it", () => {
  const t = fakeTimers();
  const sent = [];
  let now = 1_000_000;
  const s = m.createTypingSender(() => ({ typing: (id, on) => sent.push([id, on]) }), "c1", t, () => now);
  s.notify(true);
  now += 1000;
  s.notify(true);
  assert.deepEqual(sent, [["c1", true]], "second keystroke inside 3s is not sent");
  now += 3000;
  s.notify(true);
  assert.deepEqual(sent, [["c1", true], ["c1", true]]);
  t.fire(4000);
  assert.deepEqual(sent.at(-1), ["c1", false], "idle for 4s: we say we stopped");
  s.notify(true);
  s.notify(false);
  assert.deepEqual(sent.at(-1), ["c1", false], "emptying the field or sending stops it");
  assert.equal(t.pending.size, 0);
});

// ── read receipts (data) ───────────────────────────────────────────────────────────────────────
test("a read event marks my messages up to that sequence as read, and only mine", () => {
  const qc = new m.QueryClient();
  qc.setQueryData(
    m.platformKeys.thread("c1"),
    thread([msg({ id: "a", mine: true, seq: 1 }), msg({ id: "b", mine: true, seq: 2 }), msg({ id: "c", mine: true, seq: 3 }), msg({ id: "d", seq: 2 })]),
  );
  m.markMyMessagesRead(qc, "c1", 2);
  assert.deepEqual(cached(qc).map((x) => [x.id, Boolean(x.read)]), [["a", true], ["b", true], ["c", false], ["d", false]]);
});

test("the newest unread message from others is the one reported as seen", () => {
  const list = [
    msg({ id: "a", seq: 1 }),
    msg({ id: "b", seq: 2, read: true }),
    msg({ id: "c", seq: 3, mine: true }),
    msg({ id: "d", seq: 4 }),
    msg({ id: "e", seq: 5, deleted: true }),
    msg({ id: "f", seq: undefined, pending: true }),
  ];
  assert.equal(m.newestUnreadFromOthers(list).id, "d");
  assert.equal(m.newestUnreadFromOthers([msg({ read: true }), msg({ id: "x", mine: true })]), undefined);
});

// ── optimistic send, edit, delete ────────────────────────────────────────────────────────────────
let qc;
beforeEach(() => {
  qc = new m.QueryClient();
  qc.setQueryData(m.platformKeys.thread("c1"), thread([msg({ id: "m1", seq: 1 })]));
});

test("optimistic send: the message is in the thread, pending, before the server answers; then it is replaced", async () => {
  let answer;
  fetchImpl = () => new Promise((resolve) => (answer = resolve));
  const run = new m.MutationObserver(qc, m.sendMessageOptions(qc, "c1")).mutate({ body: "On my way" });
  await tick();
  const during = cached(qc);
  assert.equal(during.length, 2);
  assert.deepEqual(
    { body: during[1].body, mine: during[1].mine, pending: during[1].pending },
    { body: "On my way", mine: true, pending: true },
  );
  answer(json(201, { success: true, data: msg({ id: "s9", seq: 2, body: "On my way", mine: true }) }));
  await run;
  const after = cached(qc);
  assert.deepEqual(after.map((x) => x.id), ["m1", "s9"], "the pending copy is gone, the server copy is there once");
  assert.ok(after.every((x) => !x.pending));
});

test("a failed send removes the pending copy so nothing looks delivered", async () => {
  fetchImpl = async () => json(500, { success: false, message: "boom" });
  await assert.rejects(new m.MutationObserver(qc, m.sendMessageOptions(qc, "c1")).mutate({ body: "x" }));
  assert.deepEqual(cached(qc).map((x) => x.id), ["m1"]);
});

test("the pending copy carries the reply target", async () => {
  fetchImpl = () => new Promise(() => {});
  void new m.MutationObserver(qc, m.sendMessageOptions(qc, "c1")).mutate({ body: "re", replyTo: "m1" });
  await tick();
  assert.equal(cached(qc)[1].replyTo, "m1");
});

test("the server copy that arrives over the socket replaces my pending copy (no double)", () => {
  qc.setQueryData(
    m.platformKeys.thread("c1"),
    thread([msg({ id: "m1", seq: 1 }), msg({ id: "pending-1", mine: true, pending: true, seq: undefined })]),
  );
  m.upsertMessage(qc, "c1", msg({ id: "s2", seq: 2, mine: true, body: "hi" }), null);
  assert.deepEqual(cached(qc).map((x) => x.id), ["m1", "s2"]);
});

test("edit: the thread shows the new text with Edited set; the call is a PATCH of the message", async () => {
  qc.setQueryData(m.platformKeys.thread("c1"), thread([msg({ id: "s1", seq: 1, mine: true, body: "old" })]));
  let seen;
  fetchImpl = async (path, init) => {
    seen = { path, method: init.method, body: JSON.parse(init.body) };
    return json(200, { success: true, data: msg({ id: "s1", seq: 1, body: "new", editedAt: "2026-12-15T10:00:00Z" }) });
  };
  await new m.MutationObserver(qc, m.editMessageOptions(qc, "c1")).mutate({ messageId: "s1", body: "new" });
  assert.deepEqual(seen, { path: "/api/v1/platform/thread/c1/messages/s1", method: "PATCH", body: { body: "new" } });
  const [row] = cached(qc);
  assert.equal(row.body, "new");
  assert.ok(row.editedAt && row.mine === true, "stays mine");
});

test("delete: the thread keeps the row but marks it deleted; the call is a DELETE", async () => {
  qc.setQueryData(m.platformKeys.thread("c1"), thread([msg({ id: "s1", seq: 1, mine: true, body: "oops" })]));
  let seen;
  fetchImpl = async (path, init) => {
    seen = { path, method: init.method };
    return json(200, { success: true, data: msg({ id: "s1", seq: 1, body: "", deleted: true }) });
  };
  await new m.MutationObserver(qc, m.deleteMessageOptions(qc, "c1")).mutate("s1");
  assert.deepEqual(seen, { path: "/api/v1/platform/thread/c1/messages/s1", method: "DELETE" });
  const [row] = cached(qc);
  assert.equal(row.deleted, true);
  assert.equal(row.mine, true);
  assert.ok(m.bubble(row).includes("This message was deleted"));
});
