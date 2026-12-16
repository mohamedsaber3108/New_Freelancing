/** Polling schedule for an AI run (Spec 05). Pure, so a node test can check it. */

/** Gap before poll number `attempt` (0, 1, 2, ...): 500 ms, then growing, never above 2 s. */
export function aiPollDelay(attempt: number): number {
  return Math.min(Math.round(500 * 1.5 ** attempt), 2000);
}

/** Give up after 20 s; the baseline stays on screen. */
export const AI_POLL_LIMIT_MS = 20_000;
