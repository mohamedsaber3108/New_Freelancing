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
import { engagementHandler } from "./mock-engagement";
import { freelancerHandler } from "./mock-freelancer";
import { orgHandler } from "./mock-org";
import { platformHandler } from "./mock-platform";
import { allDiscoveryItems, emptyDiscoveryResponse, searchDiscovery } from "./mock-discovery";
import {
  consultationOutcome,
  createBooking,
  expertProfile,
  serviceOffering,
  solutionOffering,
  talentProfile,
  teamProfile,
} from "./mock-offering";
import {
  mockChangePassword,
  mockCompleteness,
  mockDeletion,
  mockForgotPassword,
  mockGoogle,
  mockLogin,
  mockOnboarding,
  mockRegister,
  mockResetPassword,
  mockSecurity,
  mockVerifications,
  mockVerifyEmail,
  mockVisibility,
  setMockVisibility,
} from "./mock-auth";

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
  if (scenario === "empty") {
    if (path.startsWith("/discovery")) {
      const mode = (options.body as { mode?: string } | undefined)?.mode ?? "talent";
      return envelope(emptyDiscoveryResponse(mode as never) as unknown as T);
    }
    return envelope(page([]) as unknown as T);
  }

  const parts = path.replace(/^\//, "").split("/");
  const [resource, id] = parts;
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
      // Spec 08 sub-resources (/projects/:id/workspace, /tasks, ...) have no mock records: answer
      // 404 like the real API would, instead of the legacy project, whose shape they do not share.
      if (parts.length > 2) fail("not_found", "No mock record for this project resource", 404);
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
      // The legal contract (/contracts/:id and its sub-resources) has no mock record: 404, which
      // ContractPanel reads as "no legal record". Only the list is mocked.
      if (id) fail("not_found", "No legal contract record in the mock data", 404);
      return envelope(page(mockContracts) as unknown as T);
    case "skills":
      return envelope(page(mockSkills) as unknown as T);
    case "opportunities":
      return envelope(page(mockOpportunities) as unknown as T);
    case "legal": {
      // Minimal mock for the legal/privacy backend so the default (offline) build keeps working.
      // In production (VITE_USE_REAL_API) these hit the real apps.legal endpoints instead.
      if (id === "documents") {
        const type = parts[2];
        if (type && parts[3] === "current") {
          return envelope({
            policyType: type,
            semanticVersion: "2026.06.01",
            status: "published",
            title: type,
            body: "",
            reacceptanceRequired: false,
            materialChange: false,
            effectiveAt: null,
          } as unknown as T);
        }
        return envelope(page([]) as unknown as T);
      }
      if (id === "acceptances") {
        if (options.method === "POST") {
          const body = (options.body ?? {}) as { policyType?: string };
          return envelope({
            uuid: `acc_${Date.now()}`,
            policyType: body.policyType ?? "terms_of_service",
            semanticVersion: "2026.06.01",
            acceptedAt: new Date().toISOString(),
          } as unknown as T);
        }
        return envelope(page([]) as unknown as T);
      }
      return envelope(page([]) as unknown as T);
    }
    case "privacy": {
      // Cookie/marketing/consents/requests mock surface (local store remains the UI source).
      if (id === "cookie-preferences") {
        const body = (options.body ?? {}) as Record<string, boolean>;
        return envelope({
          functional: body["functional"] ?? false,
          analytics: body["analytics"] ?? false,
          marketing: body["marketing"] ?? false,
          consentVersion: "",
          decidedAt: options.method === "PUT" ? new Date().toISOString() : null,
        } as unknown as T);
      }
      if (id === "marketing-preferences") {
        const body = (options.body ?? {}) as Record<string, boolean>;
        return envelope({
          email: body["email"] ?? false,
          sms: body["sms"] ?? false,
          push: body["push"] ?? false,
          partner: body["partner"] ?? false,
          suppressed: false,
        } as unknown as T);
      }
      if (id === "consents" || id === "requests") return envelope(page([]) as unknown as T);
      if (id === "overview") {
        return envelope({ consents: [], openRequests: 0 } as unknown as T);
      }
      if (id === "export") {
        return envelope({ uuid: `exp_${Date.now()}`, status: "requested" } as unknown as T);
      }
      return envelope(page([]) as unknown as T);
    }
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
    case "offerings": {
      const kind = id;
      const key = parts[2] ?? "";
      const record =
        kind === "talent"
          ? talentProfile(key)
          : kind === "service"
            ? serviceOffering(key)
            : kind === "solution"
              ? solutionOffering(key)
              : kind === "team"
                ? teamProfile(key)
                : kind === "expert"
                  ? expertProfile(key)
                  : undefined;
      if (!record) fail("not_found", "We could not find that listing", 404);
      return envelope(record as unknown as T);
    }
    case "consultations": {
      if (id === "bookings") {
        return envelope(createBooking((options.body ?? {}) as never) as unknown as T);
      }
      return envelope(consultationOutcome(id ?? "CNS-00000") as unknown as T);
    }
    case "discovery": {
      if (id === "search") {
        return envelope(
          searchDiscovery((options.body ?? { mode: "talent" }) as never) as unknown as T,
        );
      }
      if (id === "match-requests" || id === "match-invites") return envelope(page([]) as unknown as T);
      const found = allDiscoveryItems.find((item) => item.id === id);
      if (!found) fail("not_found", "Listing not found", 404);
      return envelope(found as unknown as T);
    }
    case "auth": {
      const body = (options.body ?? {}) as Record<string, never>;
      switch (id) {
        case "login":
          return envelope(mockLogin(body) as unknown as T);
        case "register":
          return envelope(mockRegister(body) as unknown as T);
        case "google":
          return envelope(mockGoogle(body) as unknown as T);
        case "forgot-password":
          return envelope(mockForgotPassword(body) as unknown as T);
        case "reset-password":
          return envelope(mockResetPassword(body) as unknown as T);
        case "verify-email":
          return envelope(mockVerifyEmail(body) as unknown as T);
        case "resend-verification":
          return envelope(mockForgotPassword(body) as unknown as T);
        case "refresh":
          return envelope(
            { accessToken: "mock.access.token.2", refreshToken: "mock.refresh.token.2" } as unknown as T,
          );
        default:
          return envelope(mockLogin(body) as unknown as T);
      }
    }
    case "onboarding":
      return envelope(mockOnboarding((options.body ?? {}) as Record<string, never>) as unknown as T);
    case "profile-completeness":
      return envelope(mockCompleteness as unknown as T);
    case "verifications": {
      if (options.method === "POST") {
        const target = (options.body as { id?: string } | undefined)?.id;
        const found = mockVerifications.find((v) => v.id === target) ?? mockVerifications[0];
        return envelope({ ...found, status: "pending", note: "Submitted for review." } as unknown as T);
      }
      return envelope(page(mockVerifications) as unknown as T);
    }
    case "security": {
      if (id === "password")
        return envelope(mockChangePassword((options.body ?? {}) as Record<string, never>) as unknown as T);
      if (id === "revoke")
        return envelope({ id: (options.body as { id?: string } | undefined)?.id ?? "" } as unknown as T);
      if (id === "revoke-all") return envelope({ revoked: 2 } as unknown as T);
      return envelope(mockSecurity as unknown as T);
    }
    case "account": {
      if (id === "visibility") {
        if (options.method === "POST") {
          const next = (options.body as { visibility?: string } | undefined)?.visibility;
          if (next) setMockVisibility(next as never);
        }
        return envelope({ visibility: mockVisibility } as unknown as T);
      }
      if (id === "deletion") {
        if (options.method === "POST") {
          return envelope({ ...mockDeletion, requestedAt: new Date().toISOString() } as unknown as T);
        }
        return envelope(mockDeletion as unknown as T);
      }
      fail("not_found", "No account handler", 404);
      break;
    }
    case "freelancer": {
      const body = (options.body ?? {}) as Record<string, unknown>;
      return envelope(freelancerHandler(id ?? "", parts[2], body) as unknown as T);
    }
    case "org": {
      const body = (options.body ?? {}) as Record<string, unknown>;
      return envelope(orgHandler(id ?? "", parts[2], parts[3], body) as unknown as T);
    }
    case "platform": {
      const body = (options.body ?? {}) as Record<string, unknown>;
      try {
        return envelope(platformHandler(id ?? "", parts[2], body) as unknown as T);
      } catch {
        fail("not_found", `No mock handler for /platform/${id ?? ""}`, 404);
      }
      break;
    }
    case "engagement": {
      const body = (options.body ?? {}) as Record<string, never>;
      return envelope(engagementHandler(id ?? "", body) as unknown as T);
    }
    default:
      fail("not_found", `No mock handler for /${resource}`, 404);
  }
}
