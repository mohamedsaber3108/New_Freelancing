/**
 * Browser error reporting (spec 13 task 6, spec 14 task 8).
 *
 * Off unless `VITE_SENTRY_DSN` was set at build time. The SDK is loaded with a dynamic import only
 * when a DSN exists, so a build without one carries none of its code. `release` is the git sha the
 * build was made from (`VITE_GIT_SHA`), the same value the backend reports as its release.
 * No personal data is sent: `sendDefaultPii` stays false and no user object is set.
 */

export type SentryEnv = { VITE_SENTRY_DSN?: string; VITE_GIT_SHA?: string; MODE?: string };

export type SentryConfig = {
  dsn: string;
  release: string;
  environment: string;
  sendDefaultPii: false;
  tracesSampleRate: 0;
};

/** The init options, or null when no DSN is set (init must then be skipped). */
export function sentryConfig(env: SentryEnv | undefined): SentryConfig | null {
  const dsn = env?.VITE_SENTRY_DSN?.trim();
  if (!dsn) return null;
  return {
    dsn,
    release: env?.VITE_GIT_SHA?.trim() || "unknown",
    environment: env?.MODE || "production",
    sendDefaultPii: false,
    tracesSampleRate: 0,
  };
}

type SentryModule = typeof import("@sentry/react");

let sdk: SentryModule | null = null;
let starting: Promise<void> | null = null;

/** Start Sentry in the browser. Safe to call more than once. Returns false when skipped. */
export function initSentry(
  env: SentryEnv | undefined = import.meta.env as SentryEnv | undefined,
): Promise<boolean> {
  const config = sentryConfig(env);
  if (!config || typeof window === "undefined") return Promise.resolve(false);
  starting ??= import("@sentry/react").then((mod) => {
    mod.init(config);
    sdk = mod;
  });
  return starting.then(() => true);
}

/** Send one error. Does nothing when Sentry is not running. */
export function captureRouteError(error: unknown, context: Record<string, string> = {}) {
  sdk?.captureException(error, { tags: context });
}
