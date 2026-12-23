/**
 * Skill-test timer arithmetic (Spec 09 task 5). The server is the judge of time; the screen only
 * shows what is left, measured against the server clock read when the attempt loaded. No imports,
 * so node tests can run it.
 */
export function clockOffsetMs(serverNowIso: string, deviceNowMs: number): number {
  return Date.parse(serverNowIso) - deviceNowMs;
}

/** Whole seconds left, never below zero. */
export function secondsLeft(expiresAtIso: string, offsetMs: number, deviceNowMs: number): number {
  return Math.max(0, Math.floor((Date.parse(expiresAtIso) - (deviceNowMs + offsetMs)) / 1000));
}

export function clockParts(seconds: number): { minutes: number; seconds: number } {
  const s = Math.max(0, Math.floor(seconds));
  return { minutes: Math.floor(s / 60), seconds: s % 60 };
}
