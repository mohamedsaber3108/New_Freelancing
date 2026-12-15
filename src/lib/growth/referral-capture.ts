/**
 * Keeps a referral code from a link (?ref=CODE) until the visitor signs up or signs in, then it is
 * attached once. Stored in sessionStorage only, so it dies with the tab.
 */
export const REFERRAL_KEY = "usam-referral-code";

type Store = Pick<Storage, "getItem" | "setItem" | "removeItem">;

/** Codes are short letters and digits (the server uses up to 16). Anything else is ignored. */
export function cleanReferralCode(raw: string | null | undefined): string | null {
  const code = (raw ?? "").trim().toUpperCase();
  return /^[A-Z0-9]{4,16}$/.test(code) ? code : null;
}

/** Reads `ref` from a query string such as "?ref=abc123" and keeps it. Returns the saved code. */
export function captureReferralFromSearch(search: string, store: Store | null = session()): string | null {
  const code = cleanReferralCode(new URLSearchParams(search).get("ref"));
  if (code && store) {
    try {
      store.setItem(REFERRAL_KEY, code);
    } catch {
      /* storage full or blocked: the code is simply not kept */
    }
  }
  return code;
}

export function pendingReferralCode(store: Store | null = session()): string | null {
  try {
    return cleanReferralCode(store?.getItem(REFERRAL_KEY));
  } catch {
    return null;
  }
}

export function clearReferralCode(store: Store | null = session()): void {
  try {
    store?.removeItem(REFERRAL_KEY);
  } catch {
    /* nothing to clear */
  }
}

function session(): Store | null {
  try {
    return typeof window === "undefined" ? null : window.sessionStorage;
  } catch {
    return null;
  }
}
