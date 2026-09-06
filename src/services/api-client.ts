/**
 * Transport abstraction.
 *
 * UI components NEVER call fetch/axios. They call hooks -> services -> this client.
 * Today every request is resolved by the mock adapter. Swapping to the real
 * Django REST API is a one-line change of `resolveRequest`.
 */
import type { ApiEnvelope, ApiError, Paginated } from "@/types";

import { mockAdapter } from "./mocks/mock-adapter";

export type RequestOptions = {
  method?: "GET" | "POST" | "PATCH" | "PUT" | "DELETE";
  body?: unknown;
  query?: Record<string, string | number | boolean | undefined>;
  signal?: AbortSignal;
};

export const API_BASE_URL = "/api";

export function isApiError(value: unknown): value is ApiError {
  return typeof value === "object" && value !== null && "code" in value && "status" in value;
}

export function toApiError(error: unknown): ApiError {
  if (isApiError(error)) return error;
  return {
    status: 500,
    code: "server",
    message: error instanceof Error ? error.message : "Unexpected error",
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
      message: envelope.message,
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

/** Replace this with a real fetch call when the backend is ready. */
async function resolveRequest<T>(
  path: string,
  options: RequestOptions,
): Promise<ApiEnvelope<T>> {
  return mockAdapter<T>(path, options);
}

export function buildEnvelope<T>(data: T, message = "OK"): ApiEnvelope<T> {
  return { success: true, data, message, errors: null };
}

export function buildPage<T>(results: T[], count = results.length): Paginated<T> {
  return { count, next: null, previous: null, results };
}
