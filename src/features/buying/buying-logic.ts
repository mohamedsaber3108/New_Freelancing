/**
 * Pure rules of the buying screens (Spec 11 tasks 4, 5, 6, 8). No imports, so
 * `scripts/gaps-11.test.mjs` runs them under node. The server checks every rule again.
 */
export const DEADLINE_HOURS = [24, 72, 168] as const;
export const MAX_BRIEF = 4000;
export const METERING = ["per_slot", "per_minute"] as const;
export type Metering = (typeof METERING)[number];

export const MAX_SLOTS = 3;
export const SLOT_MIN = 15;
export const SLOT_MAX = 120;
export const MAX_WEEKLY_HOURS = 40;

const positive = (text: string) => Number.isFinite(Number(text)) && Number(text) > 0 && text.trim() !== "";

export function canAskEstimate(brief: string, hours: number): boolean {
  return brief.length <= MAX_BRIEF && (DEADLINE_HOURS as readonly number[]).includes(hours);
}

export function canSendEstimate(amount: string, days: string): boolean {
  const d = Number(days);
  return positive(amount) && Number.isInteger(d) && d >= 1 && d <= 3650;
}

export type EstimateView = {
  status: string;
  price?: { amount: string; currency: string; sampleSize: number };
};

/** What the page may say about an estimate request: a price only when the server priced it. */
export function estimateState(e: EstimateView): "open" | "priced" | "not_enough" | "other" {
  if (e.status === "priced" && e.price) return "priced";
  if (e.status === "open") return "open";
  if (e.status === "not_enough") return "not_enough";
  return "other";
}

/** Empty minutes are fine: a call held in the app is measured by the server. Typed minutes are the fallback. */
export function canCompleteConsultation(minutes: string): boolean {
  if (minutes.trim() === "") return true;
  const n = Number(minutes);
  return Number.isInteger(n) && n >= 1 && n <= 480;
}

export function splitNotes(text: string): string[] {
  return text
    .split("\n")
    .map((l) => l.trim().slice(0, 500))
    .filter(Boolean)
    .slice(0, 30);
}

export function canPublishSlot(start: string, end: string, now = Date.now()): boolean {
  const s = Date.parse(start);
  const e = Date.parse(end);
  return Number.isFinite(s) && Number.isFinite(e) && s > now && e > s && e - s <= 8 * 3600_000;
}

export function canPreviewSquad(solutionId: string, budget: string, currency: string): boolean {
  return solutionId !== "" && positive(budget) && /^[A-Z]{3}$/.test(currency);
}

/** Squad actions follow the server status: draft the contract once, then show the invoice. */
export function squadActions(s: { status: string; gaps: string[]; contractId: string | null }) {
  return {
    canDraftContract: s.status === "proposed" && s.gaps.length === 0 && !s.contractId,
    hasContract: Boolean(s.contractId),
  };
}

/** Local "YYYY-MM-DDTHH:mm" inputs to the ISO times the server wants. null when not valid. */
export function toSlot(
  localStart: string,
  minutes: number,
  now = Date.now(),
): { start: string; end: string } | null {
  const s = Date.parse(localStart);
  if (!Number.isFinite(s) || minutes < SLOT_MIN || minutes > SLOT_MAX) return null;
  if (s < now + 3600_000) return null;
  return { start: new Date(s).toISOString(), end: new Date(s + minutes * 60_000).toISOString() };
}

export function isHttps(link: string): boolean {
  if (link.trim() === "") return true; // the link is optional
  try {
    const u = new URL(link.trim());
    return u.protocol === "https:" && link.trim().length <= 300 && !/\s/.test(link.trim());
  } catch {
    return false;
  }
}

export function canOfferInterview(slots: { start: string }[], link: string): boolean {
  const starts = new Set(slots.map((s) => s.start));
  return slots.length >= 1 && slots.length <= MAX_SLOTS && starts.size === slots.length && isHttps(link);
}

/** Buttons for one interview row, by who is looking and its status. */
export function interviewActions(i: { status: string; myRole: string }): string[] {
  if (i.status === "proposed") return i.myRole === "provider" ? ["pick", "decline", "cancel"] : ["cancel", "link"];
  if (i.status === "confirmed") return ["cancel", "link"];
  return [];
}

/**
 * What the "Join" control does for one interview (Spec 11 task 8 / Spec 07 calls).
 * call = open the call panel on the interview's room; link = open the pasted https link; null = hide.
 * `callsOn` is the build flag (VITE_CALLS_ENABLED). Only a confirmed interview can be joined.
 */
export function interviewJoin(
  i: { status: string; link: string; callRoomId?: string | null },
  callsOn: boolean,
): "call" | "link" | null {
  if (i.status !== "confirmed") return null;
  if (callsOn && i.callRoomId) return "call";
  if (i.link.trim() !== "" && isHttps(i.link)) return "link";
  return null;
}

export function canRehire(c: { myRole: string | null; completedProject?: boolean | undefined }): boolean {
  return c.myRole === "client" && c.completedProject === true;
}

export function validWeeklyHours(text: string): boolean {
  const n = Number(text);
  return Number.isInteger(n) && n >= 1 && n <= MAX_WEEKLY_HOURS;
}
