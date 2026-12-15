/**
 * A random id for this browser, sent as X-Device-Id when a referral code is attached.
 * The server stores only a salted hash. It is not a login and not used for ads.
 */
export const DEVICE_ID_KEY = "usam-device-id";
export const DEVICE_ID_HEADER = "X-Device-Id";

type Store = Pick<Storage, "getItem" | "setItem">;

function newId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") return crypto.randomUUID();
  return `d${Date.now().toString(36)}${Math.random().toString(36).slice(2, 12)}`;
}

/** Returns the saved id, creating one on first use. With no storage (private mode) it returns "". */
export function getDeviceId(store: Store | null = browserStore()): string {
  if (!store) return "";
  try {
    const saved = store.getItem(DEVICE_ID_KEY);
    if (saved) return saved;
    const id = newId();
    store.setItem(DEVICE_ID_KEY, id);
    return id;
  } catch {
    return "";
  }
}

function browserStore(): Store | null {
  try {
    return typeof window === "undefined" ? null : window.localStorage;
  } catch {
    return null;
  }
}
