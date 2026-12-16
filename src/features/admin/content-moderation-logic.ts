/**
 * Rules of the review, message and profile moderation tabs (Spec 12 task 2). No imports, so
 * `scripts/gaps-12.test.mjs` runs them under node. They mirror RULES in
 * backend/apps/marketplace/content_moderation.py; the server stays the judge.
 */
export const CONTENT_KINDS = ["review", "message", "profile"] as const;
export type Kind = (typeof CONTENT_KINDS)[number];

export const CONTENT_STATUSES: Record<Kind, readonly string[]> = {
  review: ["held", "submitted", "hidden", "rejected"],
  message: ["flagged", "removed"],
  profile: ["flagged", "hidden"],
};

export const DEFAULT_STATUS: Record<Kind, string> = {
  review: "held",
  message: "flagged",
  profile: "flagged",
};

/** Actions offered for an item in a given status. */
export function contentActions(kind: Kind, status: string): string[] {
  const table: Record<Kind, Record<string, string[]>> = {
    review: { held: ["approve", "reject"], submitted: ["hide"], hidden: ["restore"] },
    message: { flagged: ["dismiss", "remove"], removed: ["restore"] },
    profile: { flagged: ["dismiss", "hide"], hidden: ["restore"] },
  };
  return table[kind][status] ?? [];
}

const NEEDS_REASON = new Set(["reject", "hide", "remove"]);
export function reasonRequired(action: string): boolean {
  return NEEDS_REASON.has(action);
}
