/** Pure rules for the payment return page and the milestone timer. No React, so a node test can
 * check them. The return page decides what to show from our own status endpoint only. */

export type PaymentReturnView = "none" | "error" | "succeeded" | "failed" | "review" | "pending";

export function paymentReturnView(
  intentId: string | undefined,
  isError: boolean,
  state: string | undefined,
): PaymentReturnView {
  if (!intentId) return "none";
  if (isError) return "error";
  if (state === "succeeded") return "succeeded";
  if (state === "failed" || state === "refunded") return "failed";
  if (state === "needs_review") return "review";
  return "pending";
}

/** Whole days until the platform accepts for the client. null = no valid date; <= 0 = due. */
export function autoReleaseDaysLeft(at: string | null | undefined, now: number): number | null {
  if (!at) return null;
  const ms = new Date(at).getTime() - now;
  if (Number.isNaN(ms)) return null;
  return Math.ceil(ms / 86_400_000);
}
