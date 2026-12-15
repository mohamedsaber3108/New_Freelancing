/**
 * Rules of the workspace "Open a dispute" form (Spec 08 button, Spec 09 function). Plain data and
 * functions with no imports, so `scripts/gaps-09-12.test.mjs` can run them under node.
 * The codes and the minimum length are the ones the server checks (apps/trust/disputes.py,
 * apps/engagement/delivery.py); the server stays the judge.
 */
export const DISPUTE_CODES = [
  "not_delivered",
  "quality",
  "scope",
  "late",
  "unresponsive",
  "other",
] as const;

export type DisputeCode = (typeof DISPUTE_CODES)[number];

export const MIN_DISPUTE_REASON = 10;
export const MAX_DISPUTE_REASON = 2000;

/** Milestone states from which the client may open a dispute (money still held or being held). */
export const DISPUTABLE_STATES = [
  "funded",
  "in_progress",
  "submitted",
  "revision_requested",
  "accepted",
] as const;

export function canOpenDispute(state: string | undefined): boolean {
  return (DISPUTABLE_STATES as readonly string[]).includes(state ?? "");
}

export function disputeReady(reason: string, code: string): boolean {
  const n = reason.trim().length;
  return n >= MIN_DISPUTE_REASON && n <= MAX_DISPUTE_REASON && DISPUTE_CODES.includes(code as DisputeCode);
}
