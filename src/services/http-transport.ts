/**
 * Real HTTP transport for the USAM backend.
 *
 * This is the ONE place that talks to the network. It preserves the exact contract the
 * rest of the frontend already depends on: every call resolves to an `ApiEnvelope<T>`
 * ({ success, data, message, errors }), and failures throw an `ApiError`
 * ({ status, code, message, fieldErrors }) — identical to the mock adapter — so no UI,
 * hook, or service needs to change.
 *
 * Responsibilities:
 *  - Prefix requests with the versioned API base (`${VITE_API_URL}/api/v1`).
 *  - Attach the JWT access token from the auth store.
 *  - On 401, transparently refresh the token (rotation) once and retry.
 *  - Send an Idempotency-Key on mutating requests.
 *  - Propagate an X-Request-ID for tracing.
 *  - Map the backend error envelope onto the frontend `ApiError` shape/codes.
 */
import type { ApiEnvelope, ApiError } from "@/types";
import { useAuthStore } from "@/stores/auth-store";
import type { RequestOptions } from "./api-client";
import { errorMessage } from "./error-messages";
import {
  STEP_UP_HEADER,
  lockoutMessage,
  obtainStepUpToken,
  parseRetryAfter,
  stepUpRequiredMessage,
} from "./step-up";

const RAW_BASE =
  (import.meta.env?.["VITE_API_URL"] as string | undefined)?.replace(/\/$/, "") ?? "";
/** Versioned API root. When VITE_API_URL is unset we use a relative /api/v1 (same-origin/proxy). */
export const REAL_API_BASE = `${RAW_BASE}/api/v1`;

/** Backend error codes → frontend ApiError codes (keeps existing UI branches working). */
function mapErrorCode(backendCode: string | undefined, status: number): ApiError["code"] {
  switch (backendCode) {
    case "AUTHENTICATION_REQUIRED":
      return "unauthorized";
    case "AUTHORIZATION_DENIED":
      return "forbidden";
    case "RESOURCE_NOT_FOUND":
      return "not_found";
    case "VALIDATION_ERROR":
      return "validation";
    case "STEP_UP_REQUIRED":
      return "step_up_required";
    case "RATE_LIMITED":
      return "rate_limit";
    case "CONFLICT":
    case "INVALID_STATE":
    case "IDEMPOTENCY_CONFLICT":
      return "conflict";
    default:
      break;
  }
  if (status === 401) return "unauthorized";
  if (status === 403) return "forbidden";
  if (status === 404) return "not_found";
  if (status === 409) return "conflict";
  if (status === 422 || status === 400) return "validation";
  if (status === 429) return "rate_limit";
  if (status === 0) return "offline";
  return "server";
}

function buildUrl(path: string, query?: RequestOptions["query"]): string {
  const url = new URL(`${REAL_API_BASE}${path}`, window.location.origin);
  if (query) {
    for (const [key, value] of Object.entries(query)) {
      if (value !== undefined) url.searchParams.set(key, String(value));
    }
  }
  return url.toString();
}

function requestId(): string {
  return (crypto.randomUUID?.() ?? `${Date.now()}-${Math.random().toString(16).slice(2)}`).replace(
    /-/g,
    "",
  );
}

function isMutation(method: string): boolean {
  return method !== "GET" && method !== "HEAD";
}

async function rawFetch<T>(
  path: string,
  options: RequestOptions,
  accessToken: string | null,
): Promise<Response> {
  const method = options.method ?? "GET";
  const headers: Record<string, string> = {
    Accept: "application/json",
    "X-Request-ID": requestId(),
    ...options.headers,
  };
  if (options.body !== undefined) headers["Content-Type"] = "application/json";
  if (accessToken) headers["Authorization"] = `Bearer ${accessToken}`;
  if (isMutation(method)) headers["Idempotency-Key"] = requestId();
  if (options.stepUpToken) headers[STEP_UP_HEADER] = options.stepUpToken;

  // Build RequestInit conditionally: with exactOptionalPropertyTypes, optional fields must be
  // omitted rather than set to `undefined`.
  const init: RequestInit = { method, headers, credentials: "include" };
  if (options.body !== undefined) init.body = JSON.stringify(options.body);
  if (options.signal) init.signal = options.signal;

  return fetch(buildUrl(path, options.query), init);
}

/** Attempt a one-time refresh-token rotation. Returns the new access token or null. */
export async function tryRefresh(): Promise<string | null> {
  const store = useAuthStore.getState();
  const refreshToken = store.refreshToken;
  if (!refreshToken) return null;
  try {
    const resp = await fetch(buildUrl("/auth/refresh"), {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ refreshToken }),
      credentials: "include",
    });
    if (!resp.ok) return null;
    const envelope = (await resp.json()) as ApiEnvelope<{
      accessToken: string;
      refreshToken: string;
    }>;
    if (!envelope.success) return null;
    const user = store.user;
    if (user) {
      store.setSession({
        user,
        accessToken: envelope.data.accessToken,
        refreshToken: envelope.data.refreshToken,
      });
    }
    return envelope.data.accessToken;
  } catch {
    return null;
  }
}

async function apiRequestStepUp(password: string): Promise<{ stepUpToken: string }> {
  const envelope = await realResolveRequest<{ stepUpToken: string }>("/auth/step-up", {
    method: "POST",
    body: { password },
  });
  if (!envelope.success) throw new Error(envelope.message);
  return envelope.data;
}

export async function realResolveRequest<T>(
  path: string,
  options: RequestOptions,
): Promise<ApiEnvelope<T>> {
  const store = useAuthStore.getState();
  let accessToken = store.accessToken;

  let response: Response;
  try {
    response = await rawFetch<T>(path, options, accessToken);
  } catch {
    // Network failure → offline ApiError (matches mock adapter's offline scenario).
    const error: ApiError = {
      status: 0,
      code: "offline",
      message: errorMessage("offline"),
      fieldErrors: null,
    };
    throw error;
  }

  // Transparent refresh + single retry on 401 (only if we have a refresh token).
  if (response.status === 401 && store.refreshToken) {
    const newToken = await tryRefresh();
    if (newToken) {
      accessToken = newToken;
      try {
        response = await rawFetch<T>(path, options, accessToken);
      } catch {
        const error: ApiError = {
          status: 0,
          code: "offline",
          message: errorMessage("offline"),
          fieldErrors: null,
        };
        throw error;
      }
    } else {
      useAuthStore.getState().expireSession();
    }
  }

  let payload: unknown = null;
  const text = await response.text();
  if (text) {
    try {
      payload = JSON.parse(text);
    } catch {
      payload = null;
    }
  }

  const envelope = payload as Partial<ApiEnvelope<T>> | null;

  if (response.ok && envelope && envelope.success) {
    return envelope as ApiEnvelope<T>;
  }

  // Error path → throw ApiError in the exact frontend shape.
  const backendCode = (envelope as { code?: string } | null)?.code;
  const code = mapErrorCode(backendCode, response.status);
  const reference = (envelope as { request_id?: string } | null)?.request_id;
  const error: ApiError = {
    status: response.status,
    code,
    message: errorMessage(code, envelope?.message, path),
    ...(reference ? { requestId: reference } : {}),
    fieldErrors: (envelope?.errors as ApiError["fieldErrors"]) ?? null,
  };

  // Step-up: ask for the password, then retry exactly once with the proof header.
  if (error.code === "step_up_required") {
    error.message = stepUpRequiredMessage();
    if (!options.stepUpToken) {
      const token = await obtainStepUpToken(async (password) => {
        const proof = await apiRequestStepUp(password);
        return proof.stepUpToken;
      });
      if (token) return realResolveRequest<T>(path, { ...options, stepUpToken: token });
    }
  }

  // Lockout / throttle: bilingual message using Retry-After when the server sent it.
  if (error.code === "rate_limit") {
    const retryAfter = parseRetryAfter(response.headers.get("Retry-After"));
    if (retryAfter) error.retryAfterSeconds = retryAfter;
    error.message = lockoutMessage(retryAfter);
  }
  throw error;
}

/** Download a non-JSON file (CSV) with the session's bearer credential. False on any error. */
export async function downloadAuthed(path: string, filename: string): Promise<boolean> {
  try {
    const response = await rawFetch(path, {}, useAuthStore.getState().accessToken);
    if (!response.ok) return false;
    const url = URL.createObjectURL(await response.blob());
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
    return true;
  } catch {
    return false;
  }
}
