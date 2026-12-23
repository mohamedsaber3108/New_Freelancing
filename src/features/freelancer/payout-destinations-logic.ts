/**
 * Rules of the payout destinations screen (Spec 06 task 7, req 4). Plain data and functions with
 * no imports, so a node test can run them. The server is the judge: it holds a new destination for
 * its own hold time (setting PAYOUT_DESTINATION_CHANGE_COOLDOWN_HOURS) and asks for a step-up on
 * add and on switch. This file never hard-codes the number of hours; it reads the end time the
 * server returns as `cooldownUntil`.
 */

export type PayoutDestination = {
  id: string;
  kind: "bank" | "wallet";
  label: string;
  mask: string;
  active: boolean;
  verified: boolean;
  /** End of the hold, ISO time. null when no change is waiting. */
  cooldownUntil: string | null;
};

export type DestinationStatus = "active" | "waiting" | "ready" | "inactive";

/**
 * active   = money goes here.
 * waiting  = a change to this account is still held; it cannot be switched on yet.
 * ready    = the hold is over; the owner can switch to it (needs step-up).
 * inactive = replaced earlier, or never switched on.
 */
export function destinationStatus(d: PayoutDestination, now: number): DestinationStatus {
  if (d.active) return "active";
  if (!d.cooldownUntil) return "inactive";
  const end = new Date(d.cooldownUntil).getTime();
  if (Number.isNaN(end)) return "inactive";
  return end > now ? "waiting" : "ready";
}

/** Whole hours left in a hold, rounded up; 0 when over or the date is not valid. */
export function holdHoursLeft(cooldownUntil: string | null | undefined, now: number): number {
  if (!cooldownUntil) return 0;
  const ms = new Date(cooldownUntil).getTime() - now;
  if (Number.isNaN(ms) || ms <= 0) return 0;
  return Math.ceil(ms / 3_600_000);
}

export const MIN_REFERENCE = 6;
export const MAX_REFERENCE = 255;

export type NewDestination = { kind: string; reference: string; label: string };
export type DestinationError = "kind" | "reference";

export function validateDestination(input: NewDestination): DestinationError[] {
  const errors: DestinationError[] = [];
  if (input.kind !== "bank" && input.kind !== "wallet") errors.push("kind");
  const ref = input.reference.trim();
  if (ref.length < MIN_REFERENCE || ref.length > MAX_REFERENCE) errors.push("reference");
  return errors;
}

/** What the list shows instead of the number: the last 4 characters only. */
export function maskReference(reference: string): string {
  const ref = reference.replace(/\s+/g, "");
  return `•••• ${ref.slice(-4)}`;
}

/** The body of POST /finance/payout-destinations. The server needs a mask and a reference. */
export function addBody(input: NewDestination) {
  return {
    kind: input.kind,
    reference: input.reference.trim(),
    mask: maskReference(input.reference.trim()),
    label: input.label.trim().slice(0, 120),
  };
}
