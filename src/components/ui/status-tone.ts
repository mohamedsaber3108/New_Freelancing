/**
 * Tone for a status word. Pure, so a node test can run it. The one StatusPill uses it.
 * Moderation states have their own pill (icon + English + Arabic) so colour is never the only cue.
 */
export type StatusTone = "success" | "error" | "warning" | "neutral";

export const MODERATION_STATUSES = ["review", "rejected", "hidden"] as const;

export function statusTone(status: string): StatusTone {
  if (/paid|won|accepted|active|published|approved|current|done/i.test(status)) return "success";
  if (/overdue|lost|blocked|ignored|ending/i.test(status)) return "error";
  if (/review|pending|draft|paused|at_risk|in_review|watch/i.test(status)) return "warning";
  return "neutral";
}

export const TONE_CLASS: Record<StatusTone, string> = {
  success: "border-success/40 text-success",
  error: "border-error/40 text-error",
  warning: "border-warning/40 text-warning",
  neutral: "border-border text-muted-foreground",
};
