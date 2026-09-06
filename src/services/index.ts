/**
 * Service layer. UI never talks to the transport directly — only to these.
 * Each function maps 1:1 to a future Django REST endpoint.
 */
import { apiList, apiRequest } from "./api-client";
import type { DiscoveryFilters, DiscoveryItem, DiscoveryResponse } from "@/types/discovery";
import type {
  BookingConfirmation,
  BookingRequest,
  ConsultationOutcome,
  ExpertProfile,
  ServiceOffering,
  SolutionOffering,
  TalentProfile,
  TeamProfile,
} from "@/types/offering";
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
import type {
  AccountDeletionState,
  EmailVerificationState,
  Intent,
  OnboardingAnswers,
  OnboardingResult,
  ProfileCompleteness,
  ProfileVisibility,
  SecurityOverview,
  Session,
  VerificationItem,
} from "@/types/auth";

import type {
  CheckoutSummary,
  ContractSummary,
  DiscoveryTurn,
  DynamicQuote,
  ExtractedBrief,
  FundingResult,
  InterviewKit,
  MatchCandidate,
  ProposalDraft,
  RoutePathId,
  RoutingOption,
  SolutionBlueprint,
} from "@/types/engagement";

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

/* ------------------------------------------------------------------ */
/* Authentication, onboarding, identity, security                      */
/* ------------------------------------------------------------------ */

export const authService = {
  login: (payload: { email: string; password: string; remember?: boolean }) =>
    apiRequest<Session>("/auth/login", { method: "POST", body: payload }),
  register: (payload: {
    intent: Intent;
    firstName: string;
    lastName: string;
    email: string;
    password: string;
    country: string;
    language: "en" | "ar";
    acceptTerms: boolean;
  }) => apiRequest<Session>("/auth/register", { method: "POST", body: payload }),
  google: (payload: { intent?: Intent } = {}) =>
    apiRequest<Session>("/auth/google", { method: "POST", body: payload }),
  forgotPassword: (payload: { email: string }) =>
    apiRequest<{ email: string }>("/auth/forgot-password", { method: "POST", body: payload }),
  resetPassword: (payload: { token: string; password: string }) =>
    apiRequest<{ email: string }>("/auth/reset-password", { method: "POST", body: payload }),
  verifyEmail: (payload: { token: string }) =>
    apiRequest<{ state: EmailVerificationState }>("/auth/verify-email", {
      method: "POST",
      body: payload,
    }),
  resendVerification: (payload: { email: string }) =>
    apiRequest<{ email: string }>("/auth/resend-verification", { method: "POST", body: payload }),
  refresh: (payload: { refreshToken: string }) =>
    apiRequest<{ accessToken: string; refreshToken: string }>("/auth/refresh", {
      method: "POST",
      body: payload,
    }),
};

export const onboardingService = {
  submit: (payload: { intent: Intent; answers: OnboardingAnswers }) =>
    apiRequest<OnboardingResult>("/onboarding", { method: "POST", body: payload }),
  completeness: (params: ListParams = {}) =>
    apiRequest<ProfileCompleteness>("/profile-completeness", { query: params }),
};

export const identityService = {
  list: (params: ListParams = {}) => apiList<VerificationItem>("/verifications", { query: params }),
  submit: (payload: { id: string }) =>
    apiRequest<VerificationItem>("/verifications", { method: "POST", body: payload }),
};

export const securityService = {
  overview: (params: ListParams = {}) =>
    apiRequest<SecurityOverview>("/security", { query: params }),
  changePassword: (payload: { currentPassword: string; password: string }) =>
    apiRequest<{ updatedAt: string }>("/security/password", { method: "POST", body: payload }),
  revokeSession: (payload: { id: string }) =>
    apiRequest<{ id: string }>("/security/revoke", { method: "POST", body: payload }),
  signOutAll: () => apiRequest<{ revoked: number }>("/security/revoke-all", { method: "POST" }),
};

export const accountService = {
  visibility: (params: ListParams = {}) =>
    apiRequest<{ visibility: ProfileVisibility }>("/account/visibility", { query: params }),
  setVisibility: (payload: { visibility: ProfileVisibility }) =>
    apiRequest<{ visibility: ProfileVisibility }>("/account/visibility", {
      method: "POST",
      body: payload,
    }),
  deletionState: () => apiRequest<AccountDeletionState>("/account/deletion"),
  requestDeletion: (payload: { reason: string; confirmation: string }) =>
    apiRequest<AccountDeletionState>("/account/deletion", { method: "POST", body: payload }),
};

export const offeringService = {
  talent: (username: string) => apiRequest<TalentProfile>(`/offerings/talent/${username}`),
  service: (slug: string) => apiRequest<ServiceOffering>(`/offerings/service/${slug}`),
  solution: (slug: string) => apiRequest<SolutionOffering>(`/offerings/solution/${slug}`),
  team: (id: string) => apiRequest<TeamProfile>(`/offerings/team/${id}`),
  expert: (id: string) => apiRequest<ExpertProfile>(`/offerings/expert/${id}`),
};

export const consultationService = {
  book: (payload: BookingRequest) =>
    apiRequest<BookingConfirmation>("/consultations/bookings", { method: "POST", body: payload }),
  outcome: (reference: string) => apiRequest<ConsultationOutcome>(`/consultations/${reference}`),
};

export const discoveryService = {
  search: (filters: DiscoveryFilters) =>
    apiRequest<DiscoveryResponse>("/discovery/search", {
      method: "POST",
      body: filters,
      ...(filters.scenario ? { query: { scenario: filters.scenario } } : {}),
    }),
  item: (id: string) => apiRequest<DiscoveryItem>(`/discovery/${id}`),
};

/* ------------------------------------------------------------------ */
/* Problem → engagement journey                                        */
/* ------------------------------------------------------------------ */

export const engagementService = {
  analyze: (payload: { text: string; attachments: number }) =>
    apiRequest<{ brief: ExtractedBrief; turn: DiscoveryTurn }>("/engagement/analyze", {
      method: "POST",
      body: payload,
    }),
  reply: (payload: { text: string; turnIndex: number }) =>
    apiRequest<DiscoveryTurn>("/engagement/reply", { method: "POST", body: payload }),
  route: (payload: { brief: ExtractedBrief }) =>
    apiList<RoutingOption>("/engagement/route", { method: "POST", body: payload }),
  blueprint: (payload: { brief: ExtractedBrief; path: RoutePathId }) =>
    apiRequest<SolutionBlueprint>("/engagement/blueprint", { method: "POST", body: payload }),
  matches: (payload: { brief: ExtractedBrief; path: RoutePathId }) =>
    apiList<MatchCandidate>("/engagement/matches", { method: "POST", body: payload }),
  interview: (payload: { candidate: MatchCandidate; brief: ExtractedBrief }) =>
    apiRequest<InterviewKit>("/engagement/interview", { method: "POST", body: payload }),
  proposal: (payload: { candidate: MatchCandidate; brief: ExtractedBrief; blueprint: SolutionBlueprint }) =>
    apiRequest<ProposalDraft>("/engagement/proposal", { method: "POST", body: payload }),
  quote: (payload: {
    base: number;
    currency: string;
    addons: { id: string; label: string; detail: string; amount: number }[];
    complexity: number;
    rush: boolean;
    teamSize: number;
    weeks: number;
    taxable: boolean;
  }) => apiRequest<DynamicQuote>("/engagement/quote", { method: "POST", body: payload }),
  contract: (payload: {
    quote: DynamicQuote;
    providerName: string;
    engagement: string;
    blueprint: SolutionBlueprint;
  }) => apiRequest<ContractSummary>("/engagement/contract", { method: "POST", body: payload }),
  checkout: (payload: { contract: ContractSummary; quote: DynamicQuote }) =>
    apiRequest<CheckoutSummary>("/engagement/checkout", { method: "POST", body: payload }),
  fund: (payload: {
    checkoutId: string;
    method: string;
    providerName: string;
    engagement: string;
    amount: number;
    currency: string;
  }) => apiRequest<FundingResult>("/engagement/fund", { method: "POST", body: payload }),
};
