/**
 * Funnel events the browser reports (spec 15 task 6). The server decides whether to keep one: it
 * stores an event only for a signed-in user who granted analytics consent, so nothing here checks
 * consent itself and nothing is sent for visitors who are signed out.
 */
export const CLIENT_EVENTS = ["brief_ready", "route_chosen"] as const;
export type ClientEvent = (typeof CLIENT_EVENTS)[number];

export type TrackedState = { briefConfirmed: boolean; path: string | null };

/** Which events a state change represents. Each fires on the change to true, never on repeats. */
export function eventsForChange(prev: TrackedState, next: TrackedState): ClientEvent[] {
  const out: ClientEvent[] = [];
  if (!prev.briefConfirmed && next.briefConfirmed) out.push("brief_ready");
  if (next.path !== null && next.path !== prev.path) out.push("route_chosen");
  return out;
}
