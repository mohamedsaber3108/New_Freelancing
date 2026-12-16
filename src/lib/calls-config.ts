/**
 * Pure settings for video calls (spec 07 task 11). No LiveKit import, so node tests can use it.
 * Calls are OFF by default: the button shows only when the build sets VITE_CALLS_ENABLED=true, and
 * the server answers 404 to every calls route unless CALLS_ENABLED is also on (docs/calls.md).
 */

export function callsEnabled(env: { VITE_CALLS_ENABLED?: string } | undefined): boolean {
  return env?.VITE_CALLS_ENABLED?.trim().toLowerCase() === "true";
}

export type JoinAnswer = { token?: string; url?: string };

/** The connection details from POST /calls/rooms/<id>/token, or null when the server gave none. */
export function connectionFrom(answer: JoinAnswer | null | undefined): { url: string; token: string } | null {
  if (!answer?.token || !answer.url) return null;
  return { url: answer.url, token: answer.token };
}

/** Recording may start only when every member agreed (the server checks too). */
export function everyoneAgreed(consent: { agreed: number; of: number } | undefined): boolean {
  return Boolean(consent) && consent!.of > 0 && consent!.agreed === consent!.of;
}
