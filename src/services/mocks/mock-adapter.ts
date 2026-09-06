/**
 * Mock adapter — the only place that fabricates responses.
 * It mimics network latency, envelope shape, pagination and error codes so the
 * UI is already exercising every state before the real API exists.
 */
import type { ApiEnvelope, ApiError, Paginated } from "@/types";
import type { RequestOptions } from "../api-client";

import {
  mockActivity,
  mockAIMessages,
  mockAISuggestions,
  mockContracts,
  mockNotifications,
  mockOpportunities,
  mockProjects,
  mockProofOfWork,
  mockProviders,
  mockReviews,
  mockServices,
  mockSkills,
  mockSolutions,
  mockTeams,
  mockUsers,
} from "./mock-data";

const LATENCY_MS = 420;

const delay = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

function envelope<T>(data: T, message = "OK"): ApiEnvelope<T> {
  return { success: true, data, message, errors: null };
}

function page<T>(results: T[]): Paginated<T> {
  return { count: results.length, next: null, previous: null, results };
}

function fail(code: ApiError["code"], message: string, status = 400): never {
  const error: ApiError = { status, code, message, fieldErrors: null };
  throw error;
}

/** Scenario switches let any screen be demoed in a non-happy state. */
function scenarioFor(path: string, query: RequestOptions["query"]): string | undefined {
  const flag = query?.["scenario"];
  if (typeof flag === "string") return flag;
  if (typeof window !== "undefined") {
    const params = new URLSearchParams(window.location.search);
    return params.get(`scenario:${path}`) ?? params.get("scenario") ?? undefined;
  }
  return undefined;
}

export async function mockAdapter<T>(
  path: string,
  options: RequestOptions = {},
): Promise<ApiEnvelope<T>> {
  await delay(LATENCY_MS);

  const scenario = scenarioFor(path, options.query);
  if (scenario === "error") fail("server", "Mock server error", 500);
  if (scenario === "forbidden") fail("forbidden", "You do not have access", 403);
  if (scenario === "notfound") fail("not_found", "Resource not found", 404);
  if (scenario === "offline") fail("offline", "Network unavailable", 0);
  if (scenario === "empty") return envelope(page([]) as unknown as T);

  const [resource, id] = path.replace(/^\//, "").split("/");
  const q = String(options.query?.["search"] ?? "").toLowerCase();

  switch (resource) {
    case "session":
      return envelope(mockUsers[0] as unknown as T);
    case "users":
      return envelope(page(mockUsers) as unknown as T);
    case "providers": {
      if (id) {
        const found = mockProviders.find((p) => p.id === id);
        if (!found) fail("not_found", "Provider not found", 404);
        return envelope(found as unknown as T);
      }
      const type = options.query?.["type"];
      const filtered = mockProviders.filter(
        (p) =>
          (!type || p.type === type) &&
          (!q || p.name.toLowerCase().includes(q) || p.skills.join(" ").toLowerCase().includes(q)),
      );
      return envelope(page(filtered) as unknown as T);
    }
    case "services":
      return envelope(page(mockServices) as unknown as T);
    case "solutions":
      return envelope(page(mockSolutions) as unknown as T);
    case "teams":
      return envelope(page(mockTeams) as unknown as T);
    case "projects": {
      if (id) {
        const found = mockProjects.find((p) => p.id === id);
        if (!found) fail("not_found", "Project not found", 404);
        return envelope(found as unknown as T);
      }
      return envelope(page(mockProjects) as unknown as T);
    }
    case "activity":
      return envelope(page(mockActivity) as unknown as T);
    case "notifications":
      return envelope(page(mockNotifications) as unknown as T);
    case "reviews":
      return envelope(page(mockReviews) as unknown as T);
    case "proof-of-work":
      return envelope(page(mockProofOfWork) as unknown as T);
    case "contracts":
      return envelope(page(mockContracts) as unknown as T);
    case "skills":
      return envelope(page(mockSkills) as unknown as T);
    case "opportunities":
      return envelope(page(mockOpportunities) as unknown as T);
    case "ai": {
      if (id === "messages") return envelope(page(mockAIMessages) as unknown as T);
      if (id === "suggestions") return envelope(page(mockAISuggestions) as unknown as T);
      if (id === "reply") {
        const prompt = (options.body as { prompt?: string } | undefined)?.prompt ?? "";
        return envelope({
          id: `ai_${Date.now()}`,
          role: "assistant",
          content: `I mapped "${prompt.slice(0, 60)}" to an activation problem. Suggested path: diagnosis → scope → expert routing → outcome monitoring.`,
          at: new Date().toISOString(),
        } as unknown as T);
      }
      return envelope(page(mockAISuggestions) as unknown as T);
    }
    case "auth": {
      const body = options.body as { email?: string; password?: string } | undefined;
      if (!body?.email) {
        const error: ApiError = {
          status: 400,
          code: "validation",
          message: "Please fix the highlighted fields",
          fieldErrors: { email: ["Email is required"] },
        };
        throw error;
      }
      return envelope(
        {
          user: { ...mockUsers[0], email: body.email },
          accessToken: "mock.access.token",
          refreshToken: "mock.refresh.token",
        } as unknown as T,
      );
    }
    default:
      fail("not_found", `No mock handler for /${resource}`, 404);
  }
}
