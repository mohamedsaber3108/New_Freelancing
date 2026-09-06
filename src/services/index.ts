/**
 * Service layer. UI never talks to the transport directly — only to these.
 * Each function maps 1:1 to a future Django REST endpoint.
 */
import { apiList, apiRequest } from "./api-client";
import type {
  ActivityItem,
  AIMessage,
  AISuggestion,
  Contract,
  NotificationItem,
  Project,
  ProofOfWork,
  Provider,
  Review,
  Service,
  Solution,
  Team,
  User,
} from "@/types";

export type ProviderFilters = { search?: string; type?: string; scenario?: string };
export type ListParams = { scenario?: string };

export const sessionService = {
  me: () => apiRequest<User>("/session"),
  signIn: (payload: { email: string; password: string }) =>
    apiRequest<{ user: User; accessToken: string; refreshToken: string }>("/auth/login", {
      method: "POST",
      body: payload,
    }),
};

export const talentService = {
  list: (filters: ProviderFilters = {}) => apiList<Provider>("/providers", { query: filters }),
  detail: (id: string) => apiRequest<Provider>(`/providers/${id}`),
  reviews: (params: ListParams = {}) => apiList<Review>("/reviews", { query: params }),
  proofOfWork: (params: ListParams = {}) => apiList<ProofOfWork>("/proof-of-work", { query: params }),
};

export const catalogService = {
  services: (params: ListParams = {}) => apiList<Service>("/services", { query: params }),
  solutions: (params: ListParams = {}) => apiList<Solution>("/solutions", { query: params }),
  teams: (params: ListParams = {}) => apiList<Team>("/teams", { query: params }),
  skills: (params: ListParams = {}) => apiList<string>("/skills", { query: params }),
};

export const projectService = {
  list: (params: ListParams = {}) => apiList<Project>("/projects", { query: params }),
  detail: (id: string) => apiRequest<Project>(`/projects/${id}`),
  activity: (params: ListParams = {}) => apiList<ActivityItem>("/activity", { query: params }),
  contracts: (params: ListParams = {}) => apiList<Contract>("/contracts", { query: params }),
};

export const notificationService = {
  list: (params: ListParams = {}) => apiList<NotificationItem>("/notifications", { query: params }),
};

export const aiService = {
  messages: () => apiList<AIMessage>("/ai/messages"),
  suggestions: (params: ListParams = {}) => apiList<AISuggestion>("/ai/suggestions", { query: params }),
  reply: (prompt: string) =>
    apiRequest<AIMessage>("/ai/reply", { method: "POST", body: { prompt } }),
};

export const opportunityService = {
  list: (params: ListParams = {}) =>
    apiList<{
      id: string;
      title: string;
      budget: { amount: number; currency: string };
      engagementType: string;
      matchScore: number;
      postedAt: string;
    }>("/opportunities", { query: params }),
};
