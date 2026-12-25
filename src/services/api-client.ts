/**
 * Transport abstraction.
 *
 * UI components NEVER call fetch/axios. They call hooks -> services -> this client.
 * Today every request is resolved by the mock adapter. Swapping to the real
 * Django REST API is a one-line change of `resolveRequest`.
 */
import type { ApiEnvelope, ApiError, Paginated } from "@/types";
import { errorMessage } from "./error-messages";

export type RequestOptions = {
  method?: "GET" | "POST" | "PATCH" | "PUT" | "DELETE";
  body?: unknown;
  query?: Record<string, string | number | boolean | undefined>;
  signal?: AbortSignal;
  /** Proof from POST /auth/step-up, sent as X-Step-Up-Token. Set by the transport on the retry. */
  stepUpToken?: string;
  /** Extra request headers (for example X-Device-Id). Cannot override Authorization or Content-Type. */
  headers?: Record<string, string>;
};

/**
 * Transport selection.
 * - Default: mock adapter (offline dev, Storybook, tests) — unchanged behavior.
 * - When VITE_USE_REAL_API === "true" (or a VITE_API_URL is provided), calls the real
 *   USAM Django backend via http-transport. The public API of this module is unchanged,
 *   so no UI/hook/service is affected either way.
 */
// Written as dotted `import.meta.env.NAME` reads (no optional chain or brackets) so the bundler can fold them at build time and drop
// the mock adapter from a real-API build.
const USE_REAL_API =
  import.meta.env.VITE_USE_REAL_API === "true" ||
  (typeof import.meta.env.VITE_API_URL === "string" && import.meta.env.VITE_API_URL.length > 0);

export const API_BASE_URL = USE_REAL_API ? "/api/v1" : "/api";

/** True only when requests are served by the in-browser mock adapter (demo data). */
export const IS_MOCK_TRANSPORT = !USE_REAL_API;

export function isApiError(value: unknown): value is ApiError {
  return typeof value === "object" && value !== null && "code" in value && "status" in value;
}

export function toApiError(error: unknown): ApiError {
  if (isApiError(error)) return error;
  return {
    status: 500,
    code: "server",
    message: errorMessage("server"),
    fieldErrors: null,
  };
}

/** Envelope unwrapping is centralized so services stay declarative. */
export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const envelope = await resolveRequest<T>(path, options);
  if (!envelope.success) {
    const error: ApiError = {
      status: 400,
      code: "validation",
      message: errorMessage("validation", envelope.message),
      fieldErrors: envelope.errors,
    };
    throw error;
  }
  return envelope.data;
}

export async function apiList<T>(
  path: string,
  options: RequestOptions = {},
): Promise<Paginated<T>> {
  return apiRequest<Paginated<T>>(path, options);
}

/**
 * Resolves a request either against the real backend or the mock adapter.
 * The mock path is preserved verbatim as the default so existing behavior is unchanged
 * unless the environment explicitly opts into the real API.
 */
async function resolveRequest<T>(path: string, options: RequestOptions): Promise<ApiEnvelope<T>> {
  if (USE_REAL_API) {
    const { realResolveRequest } = await import("./http-transport");
    return realResolveRequest<T>(path, options);
  }
  // Loaded on demand: USE_REAL_API is a build-time constant, so a real-API build drops the mock
  // adapter and its data from the bundle (about 300 KB of source), and a mock build splits it out.
  const { mockAdapter } = await import("./mocks/mock-adapter");
  return mockAdapter<T>(path, options);
}

export function buildEnvelope<T>(data: T, message = "OK"): ApiEnvelope<T> {
  return { success: true, data, message, errors: null };
}

export function buildPage<T>(results: T[], count = results.length): Paginated<T> {
  return { count, next: null, previous: null, results };
}
