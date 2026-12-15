/**
 * Pure rules of the Growth OS screens (Spec 10 tasks 7, 10, 11). No imports, so
 * `scripts/gaps-10.test.mjs` runs them under node. The server checks everything again.
 */
export const MIN_LETTER = 20; // the assistant's save-as-draft floor (the server wants a real letter)
export const REVIEW_MIN_COMMENT = 20;
export const REVIEW_MAX_COMMENT = 2000;
export const SLUG_MIN = 3;
export const SLUG_MAX = 40;

export function canSaveDraft(letter: string, price: string, currency: string): boolean {
  return letter.trim().length >= MIN_LETTER && Number(price) > 0 && /^[A-Za-z]{3}$/.test(currency);
}

export function quotaBlocked(
  quota: { unlimited: boolean; remaining: number | null } | undefined,
): boolean {
  return quota ? !quota.unlimited && quota.remaining === 0 : false;
}

export function draftPayload(a: {
  requestId: string;
  letter: string;
  price: string;
  currency: string;
  timeline: string;
}) {
  return {
    requestId: a.requestId,
    coverLetter: a.letter,
    price: a.price,
    currency: a.currency,
    ...(a.timeline.trim() ? { timeline: a.timeline.trim() } : {}),
  };
}

const RESERVED = new Set(
  "admin api app help support login register settings talent services solutions teams experts business enterprise client freelancer finance legal pricing about contact status blog usam www static assets".split(
    " ",
  ),
);

/** Same rule as the server: 3 to 40 lowercase letters or digits, single hyphens, not reserved. */
export function checkSlug(raw: string): "ok" | "format" | "reserved" {
  const slug = raw.trim().toLowerCase();
  if (slug.length < SLUG_MIN || slug.length > SLUG_MAX || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug)) {
    return "format";
  }
  return RESERVED.has(slug) ? "reserved" : "ok";
}

/** Plan buttons: the owner's prices only. No price row, no button. */
export function planActions(pro: {
  enabled: boolean;
  active: boolean;
  prices: { interval: string }[];
}): { subscribe: string[]; cancel: boolean } {
  if (!pro.enabled) return { subscribe: [], cancel: false };
  return { subscribe: pro.active ? [] : pro.prices.map((p) => p.interval), cancel: pro.active };
}

export function validReviewComment(text: string): boolean {
  const n = text.trim().length;
  return n >= REVIEW_MIN_COMMENT && n <= REVIEW_MAX_COMMENT;
}
