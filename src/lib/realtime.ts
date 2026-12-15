/**
 * WebSocket manager for /ws/ (Spec 07). One socket per tab, shared by every component.
 *
 * - The access token is sent as the first frame (`{type:"auth",token}`), never in the URL.
 * - On close it reconnects with exponential backoff and jitter. After a reconnect it
 *   re-subscribes and emits `resync`, so the app can fetch what it missed over HTTP.
 * - When the server says `auth.expired` it asks `refreshToken()` for a new token and sends it
 *   on the same socket.
 * - Components subscribe to a conversation with `subscribe(id)`; the manager counts users of
 *   each topic so two components on one conversation share one server subscription.
 *
 * Pure TypeScript with the browser WebSocket injected, so `scripts/realtime.test.mjs` can run
 * it under Node with a fake socket. No imports from the app on purpose.
 */

export type RealtimeEvent = { type: string; [key: string]: unknown };
export type RealtimeStatus = "idle" | "connecting" | "open" | "closed";

export type SocketLike = {
  readyState: number;
  send: (data: string) => void;
  close: (code?: number) => void;
  onopen: (() => void) | null;
  onmessage: ((event: { data: unknown }) => void) | null;
  onclose: ((event: { code: number }) => void) | null;
  onerror: (() => void) | null;
};

export type RealtimeDeps = {
  url: () => string;
  getToken: () => string | null;
  /** Returns a fresh access token, or null when the session is over. */
  refreshToken: () => Promise<string | null>;
  createSocket?: (url: string) => SocketLike;
  setTimer?: (fn: () => void, ms: number) => unknown;
  clearTimer?: (id: unknown) => void;
  random?: () => number;
};

const OPEN = 1;
export const CLOSE_UNAUTHENTICATED = 4401;
const BASE_DELAY_MS = 500;
const MAX_DELAY_MS = 30_000;

/** Delay before reconnect attempt `attempt` (0-based): 0.5 s, 1 s, 2 s ... capped at 30 s, with jitter. */
export function backoffDelay(attempt: number, random: () => number = Math.random): number {
  const ceiling = Math.min(MAX_DELAY_MS, BASE_DELAY_MS * 2 ** attempt);
  return Math.round(ceiling * (0.5 + random() / 2));
}

export function createRealtime(deps: RealtimeDeps) {
  const setTimer = deps.setTimer ?? ((fn, ms) => setTimeout(fn, ms));
  const clearTimer = deps.clearTimer ?? ((id) => clearTimeout(id as ReturnType<typeof setTimeout>));
  const random = deps.random ?? Math.random;

  let socket: SocketLike | null = null;
  let status: RealtimeStatus = "idle";
  let wanted = false;
  let attempts = 0;
  let everOpened = false;
  let retryTimer: unknown = null;
  let selfId: string | null = null;
  let authRetried = false;
  const topics = new Map<string, number>();
  const handlers = new Map<string, Set<(event: RealtimeEvent) => void>>();
  const statusHandlers = new Set<(status: RealtimeStatus) => void>();

  const setStatus = (next: RealtimeStatus) => {
    if (status === next) return;
    status = next;
    statusHandlers.forEach((fn) => fn(next));
  };

  const emit = (event: RealtimeEvent) => {
    handlers.get(event.type)?.forEach((fn) => fn(event));
    handlers.get("*")?.forEach((fn) => fn(event));
  };

  const sendRaw = (frame: Record<string, unknown>): boolean => {
    if (!socket || socket.readyState !== OPEN) return false;
    socket.send(JSON.stringify(frame));
    return true;
  };

  const sendAuth = () => {
    const token = deps.getToken();
    if (!token) return false;
    return sendRaw({ type: "auth", token });
  };

  const scheduleReconnect = () => {
    if (!wanted || retryTimer !== null) return;
    const delay = backoffDelay(attempts, random);
    attempts += 1;
    retryTimer = setTimer(() => {
      retryTimer = null;
      open();
    }, delay);
  };

  const onFrame = (raw: unknown) => {
    let event: RealtimeEvent;
    try {
      event = JSON.parse(String(raw)) as RealtimeEvent;
    } catch {
      return;
    }
    if (!event || typeof event.type !== "string") return;
    if (event.type === "auth.ok") {
      selfId = typeof event["user_id"] === "string" ? event["user_id"] : selfId;
      attempts = 0;
      authRetried = false;
      const reconnected = everOpened;
      everOpened = true;
      setStatus("open");
      topics.forEach((_n, id) => sendRaw({ type: "subscribe", conversation_id: id }));
      if (reconnected) emit({ type: "resync" });
      emit(event);
      return;
    }
    if (event.type === "auth.expired") {
      void deps.refreshToken().then((token) => {
        if (token) sendRaw({ type: "auth", token });
        else disconnect();
      });
      return;
    }
    emit(event);
  };

  function open() {
    if (socket || !wanted) return;
    if (!deps.getToken()) return; // not signed in: nothing to connect with
    setStatus("connecting");
    const create = deps.createSocket ?? ((url: string) => new WebSocket(url) as unknown as SocketLike);
    const ws = create(deps.url());
    socket = ws;
    ws.onopen = () => {
      sendAuth();
    };
    ws.onmessage = (event) => onFrame(event.data);
    ws.onerror = () => {
      // The close event follows and drives the reconnect.
    };
    ws.onclose = (event) => {
      if (socket !== ws) return;
      socket = null;
      setStatus("closed");
      if (event.code === CLOSE_UNAUTHENTICATED) {
        // The token was stale. Refresh once, then retry; a second refusal means a real sign-out.
        if (authRetried) return disconnect();
        authRetried = true;
        void deps.refreshToken().then((token) => {
          if (token) open();
          else disconnect();
        });
        return;
      }
      scheduleReconnect();
    };
  }

  function disconnect() {
    wanted = false;
    if (retryTimer !== null) {
      clearTimer(retryTimer);
      retryTimer = null;
    }
    const ws = socket;
    socket = null;
    ws?.close(1000);
    attempts = 0;
    everOpened = false;
    selfId = null;
    setStatus("idle");
  }

  return {
    connect() {
      wanted = true;
      open();
    },
    disconnect,
    /** Join a conversation topic. Returns a function that leaves it. */
    subscribe(conversationId: string): () => void {
      const count = topics.get(conversationId) ?? 0;
      topics.set(conversationId, count + 1);
      if (count === 0) sendRaw({ type: "subscribe", conversation_id: conversationId });
      let left = false;
      return () => {
        if (left) return;
        left = true;
        const n = (topics.get(conversationId) ?? 1) - 1;
        if (n > 0) {
          topics.set(conversationId, n);
          return;
        }
        topics.delete(conversationId);
        sendRaw({ type: "unsubscribe", conversation_id: conversationId });
      };
    },
    /** Listen for one event type, or "*" for all. Returns a function that stops listening. */
    on(type: string, fn: (event: RealtimeEvent) => void): () => void {
      const set = handlers.get(type) ?? new Set();
      set.add(fn);
      handlers.set(type, set);
      return () => set.delete(fn);
    },
    onStatus(fn: (status: RealtimeStatus) => void): () => void {
      statusHandlers.add(fn);
      return () => statusHandlers.delete(fn);
    },
    typing(conversationId: string, typing: boolean) {
      sendRaw({ type: "typing", conversation_id: conversationId, typing });
    },
    read(conversationId: string, messageId: string) {
      sendRaw({ type: "read", conversation_id: conversationId, message_id: messageId });
    },
    getStatus: () => status,
    /** The signed-in user's uuid as the server sees it (from `auth.ok`), or null. */
    getSelfId: () => selfId,
    topicCount: () => topics.size,
  };
}

export type Realtime = ReturnType<typeof createRealtime>;
