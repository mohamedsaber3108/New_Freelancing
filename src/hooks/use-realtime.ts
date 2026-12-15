/**
 * React side of the WebSocket manager (Spec 07): one bridge mounted in the app shell, and hooks
 * a conversation view uses. Nothing here calls fetch; HTTP goes through platformService.
 */
import { useQuery, useQueryClient, type QueryClient } from "@tanstack/react-query";
import { useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";

import { createRealtime, type Realtime, type RealtimeEvent } from "@/lib/realtime";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import { platformService } from "@/services";
import { tryRefresh } from "@/services/http-transport";
import { useAuthStore } from "@/stores/auth-store";
import type { ChatMessage, ConversationThread } from "@/types/platform";

import { platformKeys } from "./use-platform";

let instance: Realtime | null = null;

/** The one socket for this tab. Created on first use in the browser. */
export function getRealtime(): Realtime {
  if (!instance) {
    instance = createRealtime({
      url: () => `${window.location.protocol === "https:" ? "wss" : "ws"}://${window.location.host}/ws/`,
      getToken: () => useAuthStore.getState().accessToken,
      refreshToken: tryRefresh,
    });
  }
  return instance;
}

export const unreadKey = ["platform", "unread"] as const;
const sortBySeq = (a: ChatMessage, b: ChatMessage) => (a.seq ?? 0) - (b.seq ?? 0);

/** Put a server message into the cached thread: replace by id, or append (and drop one pending copy of mine). */
export function upsertMessage(qc: QueryClient, conversationId: string, incoming: ChatMessage, selfId: string | null) {
  qc.setQueryData<ConversationThread>(platformKeys.thread(conversationId), (thread) => {
    if (!thread) return thread;
    const mine = incoming.mine || (selfId !== null && incoming.senderId === selfId);
    const next: ChatMessage = { ...incoming, mine };
    const at = thread.messages.findIndex((m) => m.id === next.id);
    if (at >= 0) {
      const messages = thread.messages.slice();
      messages[at] = next;
      return { ...thread, messages };
    }
    const pending = mine ? thread.messages.findIndex((m) => m.pending) : -1;
    const rest = pending >= 0 ? thread.messages.filter((_m, i) => i !== pending) : thread.messages;
    return { ...thread, messages: [...rest, next].sort(sortBySeq) };
  });
}

function markMyMessagesRead(qc: QueryClient, conversationId: string, upToSeq: number) {
  qc.setQueryData<ConversationThread>(platformKeys.thread(conversationId), (thread) =>
    thread
      ? {
          ...thread,
          messages: thread.messages.map((m) =>
            m.mine && (m.seq ?? Infinity) <= upToSeq ? { ...m, read: true } : m,
          ),
        }
      : thread,
  );
}

async function resync(qc: QueryClient, since: string) {
  const threads = qc.getQueriesData<ConversationThread>({ queryKey: ["platform", "thread"] });
  const selfId = getRealtime().getSelfId();
  await Promise.all(
    threads.map(async ([key, thread]) => {
      const conversationId = String(key[2] ?? "");
      if (!thread || !conversationId) return;
      const lastSeq = Math.max(0, ...thread.messages.map((m) => m.seq ?? 0));
      try {
        const missed = await platformService.missed(conversationId, lastSeq, since);
        [...missed.updated, ...missed.messages].forEach((m) => upsertMessage(qc, conversationId, m, selfId));
        if (missed.hasMore) void qc.invalidateQueries({ queryKey: platformKeys.thread(conversationId) });
      } catch {
        void qc.invalidateQueries({ queryKey: platformKeys.thread(conversationId) });
      }
    }),
  );
  void qc.invalidateQueries({ queryKey: platformKeys.conversations });
  void qc.invalidateQueries({ queryKey: unreadKey });
}

/** Mount once (the app shell does). Connects while signed in, keeps the query cache live. */
export function useRealtimeBridge() {
  const qc = useQueryClient();
  const token = useAuthStore((s) => s.accessToken);
  const signedIn = Boolean(token);

  useEffect(() => {
    if (IS_MOCK_TRANSPORT || typeof window === "undefined") return;
    const rt = getRealtime();
    if (!signedIn) {
      rt.disconnect();
      return;
    }
    let closedAt: string | null = null;
    const offs = [
      rt.onStatus((status) => {
        if (status === "closed") closedAt = closedAt ?? new Date(Date.now() - 5000).toISOString();
      }),
      rt.on("resync", () => {
        void resync(qc, closedAt ?? new Date(Date.now() - 60_000).toISOString());
        closedAt = null;
      }),
      rt.on("message.new", (e) => {
        upsertMessage(qc, String(e["conversation_id"]), e["message"] as ChatMessage, rt.getSelfId());
        void qc.invalidateQueries({ queryKey: platformKeys.conversations });
      }),
      rt.on("message.updated", (e) =>
        upsertMessage(qc, String(e["conversation_id"]), e["message"] as ChatMessage, rt.getSelfId()),
      ),
      rt.on("message.deleted", (e) =>
        upsertMessage(qc, String(e["conversation_id"]), e["message"] as ChatMessage, rt.getSelfId()),
      ),
      rt.on("message.read", (e) => {
        if (e["reader_id"] !== rt.getSelfId()) {
          markMyMessagesRead(qc, String(e["conversation_id"]), Number(e["up_to_seq"]));
        }
      }),
      rt.on("unread", () => {
        void qc.invalidateQueries({ queryKey: unreadKey });
        void qc.invalidateQueries({ queryKey: platformKeys.conversations });
      }),
      rt.on("notification", () => {
        void qc.invalidateQueries({ queryKey: platformKeys.notifications });
        void qc.invalidateQueries({ queryKey: unreadKey });
      }),
    ];
    rt.connect();
    return () => offs.forEach((off) => off());
  }, [qc, signedIn]);
}

/** Unread chat messages and notifications for the navigation. Live through `unread` events. */
export function useUnreadCounts() {
  const signedIn = Boolean(useAuthStore((s) => s.accessToken));
  return useQuery({
    queryKey: unreadKey,
    queryFn: platformService.unread,
    enabled: !IS_MOCK_TRANSPORT && signedIn,
    staleTime: 30_000,
  });
}

/** Join a conversation's topic while the view is open. */
export function useConversationTopic(conversationId: string | null) {
  useEffect(() => {
    if (IS_MOCK_TRANSPORT || !conversationId || typeof window === "undefined") return;
    return getRealtime().subscribe(conversationId);
  }, [conversationId]);
}

const TYPING_TTL_MS = 5000;
const TYPING_SEND_EVERY_MS = 3000;

/** True while someone else in the conversation is typing; `notifyTyping` sends our own state. */
export function useTyping(conversationId: string | null) {
  const [active, setActive] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const lastSent = useRef(0);
  const idle = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (IS_MOCK_TRANSPORT || !conversationId || typeof window === "undefined") return;
    return getRealtime().on("typing", (e: RealtimeEvent) => {
      if (e["conversation_id"] !== conversationId) return;
      if (timer.current) clearTimeout(timer.current);
      const on = Boolean(e["typing"]);
      setActive(on);
      if (on) timer.current = setTimeout(() => setActive(false), TYPING_TTL_MS);
    });
  }, [conversationId]);

  useEffect(
    () => () => {
      if (timer.current) clearTimeout(timer.current);
      if (idle.current) clearTimeout(idle.current);
    },
    [],
  );

  const notifyTyping = useMemo(
    () => (typing: boolean) => {
      if (IS_MOCK_TRANSPORT || !conversationId) return;
      const rt = getRealtime();
      const now = Date.now();
      if (typing && now - lastSent.current < TYPING_SEND_EVERY_MS) return;
      lastSent.current = typing ? now : 0;
      rt.typing(conversationId, typing);
      if (idle.current) clearTimeout(idle.current);
      if (typing) idle.current = setTimeout(() => rt.typing(conversationId, false), TYPING_SEND_EVERY_MS + 1000);
    },
    [conversationId],
  );
  return { someoneTyping: active, notifyTyping };
}

/** Tell the server the newest message from others was seen, while the tab is visible. */
export function useMarkRead(conversationId: string | null, messages: ChatMessage[] | undefined) {
  const qc = useQueryClient();
  const lastMarked = useRef<string | null>(null);
  useEffect(() => {
    if (IS_MOCK_TRANSPORT || !conversationId || !messages || typeof document === "undefined") return;
    if (document.visibilityState !== "visible") return;
    const unread = messages.filter((m) => !m.mine && !m.read && !m.deleted && m.seq !== undefined && !m.pending);
    const newest = unread[unread.length - 1];
    if (!newest || lastMarked.current === newest.id) return;
    lastMarked.current = newest.id;
    getRealtime().read(conversationId, newest.id);
    void qc.invalidateQueries({ queryKey: unreadKey });
    void qc.invalidateQueries({ queryKey: platformKeys.conversations });
  }, [conversationId, messages, qc]);
}

/** The live status of the socket, for a small "reconnecting" hint. */
export function useRealtimeStatus() {
  return useSyncExternalStore(
    (cb) => (typeof window === "undefined" || IS_MOCK_TRANSPORT ? () => {} : getRealtime().onStatus(cb)),
    () => (typeof window === "undefined" || IS_MOCK_TRANSPORT ? "idle" : getRealtime().getStatus()),
    () => "idle",
  );
}
