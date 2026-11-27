/**
 * Safe return-URL handling for the auth flow.
 *
 * The USAM Master Ecosystem website links users straight to a protected feature
 * (e.g. `/login?redirect=/client/projects`). After sign-in we must return the user to
 * that intended destination — but ONLY if it is an internal, same-origin path. We never
 * follow an absolute URL, protocol-relative URL, or anything that could bounce the user
 * to an external site (open-redirect protection).
 */

/** Default landing when there is no (valid) redirect target. */
export const DEFAULT_AFTER_AUTH = "/workspace";

/**
 * Returns a safe internal path to redirect to, or null if the candidate is missing or unsafe.
 *
 * Accepted: a path that starts with a single "/" followed by a non-slash character,
 * optionally with a query string and hash (e.g. "/client/projects?tab=active").
 * Rejected: absolute URLs ("https://evil.com"), protocol-relative ("//evil.com"),
 * backslash tricks ("/\evil.com"), control chars, and anything not starting with "/".
 */
export function sanitizeRedirect(candidate: unknown): string | null {
  if (typeof candidate !== "string") return null;
  let value = candidate.trim();
  if (!value) return null;

  // Decode once so encoded "//" or "\" tricks are caught; ignore malformed encodings.
  try {
    value = decodeURIComponent(value);
  } catch {
    return null;
  }

  // Must be a root-relative path: exactly one leading slash, not "//" and not "/\".
  if (!value.startsWith("/")) return null;
  if (value.startsWith("//") || value.startsWith("/\\")) return null;

  // Reject control characters and whitespace that could smuggle a scheme.
  // eslint-disable-next-line no-control-regex -- control characters are matched on purpose
  if (/[\u0000-\u001f\u007f\s]/.test(value)) return null;

  // Reject anything that looks like it carries a scheme (e.g. "/x:https://..").
  // A legitimate internal path has no ":" before the first "/" segment boundary.
  const firstSegment = value.slice(1).split(/[/?#]/)[0] ?? "";
  if (firstSegment.includes(":")) return null;

  // Never allow redirecting back to an auth screen (would loop).
  if (/^\/(login|register|session-expired|forgot-password|reset-password)(\/|$|\?)/.test(value)) {
    return null;
  }

  return value;
}

/** Convenience: safe redirect or the default landing. */
export function resolveAfterAuth(candidate: unknown): string {
  return sanitizeRedirect(candidate) ?? DEFAULT_AFTER_AUTH;
}
