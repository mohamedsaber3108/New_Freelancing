import { QueryClient } from "@tanstack/react-query";

/** Queries (GET) retry twice on network or server errors. A 4xx answer will not change on retry. */
export function shouldRetryQuery(failureCount: number, error: unknown): boolean {
  // Same shape as ApiError (src/types). Kept dependency-free so the node test can import this file.
  const status = typeof error === "object" && error !== null ? (error as { status?: unknown }).status : undefined;
  if (typeof status === "number" && status >= 400 && status < 500) return false;
  return failureCount < 2;
}

/** Exponential backoff: 1s, 2s (capped at 8s). */
export function queryRetryDelay(attempt: number): number {
  return Math.min(1000 * 2 ** attempt, 8000);
}

/** One QueryClient configuration for the app. Mutations never retry: a repeated POST can move money twice. */
export function createQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: { retry: shouldRetryQuery, retryDelay: queryRetryDelay },
      mutations: { retry: false },
    },
  });
}
