/**
 * Rules of the staff fraud queue and vetting queue (Spec 09 tasks 6 and 9). No imports, so
 * `scripts/gaps-09-12.test.mjs` runs them under node. The server decides everything; these
 * functions only choose which buttons a row offers, so staff never see an action the server
 * would refuse.
 */
export const FRAUD_STATUSES = ["open", "confirmed", "dismissed"] as const;
export type FraudStatus = (typeof FRAUD_STATUSES)[number];

export type FraudSignalLike = { review_status: string; weight: number };

/** A signal about to be reviewed offers confirm/dismiss; a confirmed one offers restrict. */
export function fraudActions(sig: FraudSignalLike): ("confirm" | "dismiss" | "restrict")[] {
  if (sig.review_status === "open") return ["confirm", "dismiss"];
  if (sig.review_status === "confirmed") return ["restrict"];
  return [];
}

export type RiskBand = "low" | "review" | "hold";

export function bandVariant(band: string): "secondary" | "default" | "destructive" {
  return band === "hold" ? "destructive" : band === "review" ? "default" : "secondary";
}

/** Clear-hold is offered only while a hold is on. */
export function canClearHold(p: { payout_hold: boolean }): boolean {
  return p.payout_hold === true;
}

export type VettingDecision = "pass" | "fail" | "approve" | "reject";

/** Interview stage with a submitted interview: pass or fail. Portfolio stage: approve or reject. */
export function vettingDecisions(c: {
  stage: string;
  interview: { submitted: boolean } | null;
}): VettingDecision[] {
  if (c.stage === "interview" && c.interview?.submitted) return ["pass", "fail"];
  if (c.stage === "portfolio") return ["approve", "reject"];
  return [];
}

export const VETTING_STAGES = [
  "skill_test",
  "interview",
  "portfolio",
  "approved",
  "rejected",
] as const;

/** The "approve" decision awards the Verified Pro badge; staff are told before they confirm. */
export function awardsBadge(d: VettingDecision): boolean {
  return d === "approve";
}
