/**
 * Service layer. UI never talks to the transport directly — only to these.
 * Each function maps 1:1 to a future Django REST endpoint.
 */
import type { AiRunDescriptor } from "./ai";
import { apiList, apiRequest } from "./api-client";
import type {
  ClientRequest,
  Dispute,
  Integration,
  OrgMember,
  OrgPersona,
  OrgSection,
  Procurement,
  ProjectWorkspace,
  Workspace,
} from "@/types/org";
import type {
  ApprovalPolicy,
  ApprovalRequest,
  BudgetStatus,
  ConsolidatedInvoice,
  Membership,
  PoolEntry,
  PoolSearchResult,
  SpendAnalytics,
} from "@/types/business";
import type { addBody, PayoutDestination } from "@/features/freelancer/payout-destinations-logic";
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
  IntakeSession,
  InterviewKit,
  MatchCandidate,
  PaymentLinkView,
  PaymentStatus,
  ProposalDraft,
  RoutePathId,
  RoutingOption,
  SolutionBlueprint,
} from "@/types/engagement";

import type {
  AgentMessage,
  AvailabilityPlan,
  CapacityPlan,
  CaseStudy,
  ClientRecord,
  Earnings,
  EarningsSummary,
  Entitlements,
  MentorState,
  ReviewRequest,
  FreelancerAnalytics,
  FreelancerOverview,
  FreelancerProject,
  FreelancerService,
  FreelancerSettings,
  FreelancerSettingsUpdate,
  GrowthPlan,
  Invoice,
  LaunchpadState,
  LearningPlan,
  Lead,
  MatchPreferences,
  Opportunity,
  PaymentLinkRow,
  PortfolioImportPreview,
  PortfolioItem,
  PricingStat,
  ProfileStrength,
  PricingIntelligence,
  ProposalDoc,
  Reputation,
  Retainer,
  SavedSearch,
  SkillRecord,
} from "@/types/freelancer";
import type {
  AIMemorySettings,
  CalendarData,
  ChatMessage,
  Conversation,
  ConversationThread,
  MissedEvents,
  UnreadCounts,
  DataRoom,
  DocumentsData,
  FinanceOverview,
  FinanceRow,
  NotificationPreferences,
  PlatformContract,
  PlatformNotification,
  PrivacySettings,
  ProfileSettings,
  ReviewSubject,
  SupportData,
  SupportTicket,
  SystemStatus,
  TrustProfile,
} from "@/types/platform";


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
  login: (payload: { email: string; password: string; remember?: boolean; otp?: string }) =>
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
    apiRequest<{ brief: ExtractedBrief; turn: DiscoveryTurn; ai?: AiRunDescriptor; session?: IntakeSession }>(
      "/engagement/analyze",
      { method: "POST", body: payload },
    ),
  claim: (claimKey: string) =>
    apiRequest<{ claimed: boolean; sessionId: string }>("/engagement/claim", {
      method: "POST",
      body: { claimKey },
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
    /** Mobile number the payment provider requires. Only used when paying through a provider. */
    phone?: string;
  }) => apiRequest<FundingResult>("/engagement/fund", { method: "POST", body: payload }),
};

/* ------------------------------------------------------------------ */
/* Payments and escrow (spec 06)                                       */
/* ------------------------------------------------------------------ */

export const paymentService = {
  /** Payout accounts of the signed-in user. A new one is held before it can be used. */
  payoutDestinations: () =>
    apiRequest<{ results: PayoutDestination[] }>("/finance/payout-destinations"),
  /** Needs a step-up: the transport asks for the password and retries once. */
  addPayoutDestination: (body: ReturnType<typeof addBody>) =>
    apiRequest<PayoutDestination>("/finance/payout-destinations", { method: "POST", body }),
  /** Switches payouts to a held account once its hold is over. Needs a step-up. */
  confirmPayoutDestination: (id: string) =>
    apiRequest<unknown>(`/finance/payout-destinations/${id}/confirm`, { method: "POST" }),
  intentStatus: (intentId: string) =>
    apiRequest<PaymentStatus>(`/finance/payment-intents/${intentId}`),
  /** MPGS return page: sends the gateway's resultIndicator. The server compares it and asks the
   * gateway itself before it settles anything. */
  confirmPayment: (intentId: string, resultIndicator: string) =>
    apiRequest<{ intentId: string; status: PaymentStatus["status"]; outcome: string }>(
      `/finance/intents/${intentId}/confirm`,
      { method: "POST", body: { resultIndicator } },
    ),
  fundMilestone: (payload: { milestoneId: string; phone?: string }) =>
    apiRequest<FundingResult>("/finance/milestones/fund", { method: "POST", body: payload }),
  requestChanges: (payload: { milestoneId: string }) =>
    apiRequest<{ milestoneId: string; state: string }>("/finance/milestones/request-changes", {
      method: "POST",
      body: payload,
    }),
  paymentLink: (token: string) => apiRequest<PaymentLinkView>(`/finance/payment-links/${token}`),
  payLink: (token: string, payload: { phone?: string; email?: string }) =>
    apiRequest<{ intentId: string; status: string; checkout: FundingResult["checkout"] }>(
      `/finance/payment-links/${token}/pay`,
      { method: "POST", body: payload },
    ),
  linkStatus: (intentId: string) =>
    apiRequest<{ status: PaymentStatus["status"] }>(`/finance/payment-links/status/${intentId}`),
};

/* ------------------------------------------------------------------ */
/* Freelancer operating system                                         */
/* ------------------------------------------------------------------ */

export const freelancerService = {
  overview: () => apiRequest<FreelancerOverview>("/freelancer/overview"),
  opportunities: () => apiList<Opportunity>("/freelancer/opportunities"),
  opportunityAction: (payload: { id: string; action: "accept" | "save" | "ignore" }) =>
    apiRequest<Opportunity>("/freelancer/opportunities/action", { method: "POST", body: payload }),
  matchPreferences: () => apiRequest<MatchPreferences>("/freelancer/match-preferences"),
  services: () => apiList<FreelancerService>("/freelancer/services"),
  service: (id: string) => apiRequest<FreelancerService>(`/freelancer/services/${id}`),
  saveService: (payload: Partial<FreelancerService>) =>
    apiRequest<FreelancerService>("/freelancer/services/save", { method: "POST", body: payload }),
  pricing: (payload: { base?: number; complexity?: number; urgency?: number; demand?: number; title?: string }) =>
    apiRequest<PricingIntelligence>("/freelancer/pricing", { method: "POST", body: payload }),
  proposals: () => apiList<ProposalDoc>("/freelancer/proposals"),
  generateProposal: (payload: { opportunityId?: string; tone?: string }) =>
    apiRequest<ProposalDoc>("/freelancer/proposals/generate", { method: "POST", body: payload }),
  sendProposal: (id: string) =>
    apiRequest<ProposalDoc>(`/freelancer/proposals/${id}/send`, { method: "POST" }),
  withdrawProposal: (id: string) =>
    apiRequest<ProposalDoc>(`/freelancer/proposals/${id}/withdraw`, { method: "POST" }),
  projects: () => apiList<FreelancerProject>("/freelancer/projects"),
  project: (id: string) => apiRequest<FreelancerProject>(`/freelancer/projects/${id}`),
  leads: () => apiList<Lead>("/freelancer/leads"),
  clients: () => apiList<ClientRecord>("/freelancer/clients"),
  invoices: () => apiList<Invoice>("/freelancer/invoices"),
  earnings: () => apiRequest<Earnings>("/freelancer/earnings"),
  analytics: () => apiRequest<FreelancerAnalytics>("/freelancer/analytics"),
  availability: () => apiRequest<AvailabilityPlan>("/freelancer/availability"),
  saveAvailability: (payload: Partial<AvailabilityPlan>) =>
    apiRequest<AvailabilityPlan>("/freelancer/availability/save", { method: "POST", body: payload }),
  capacity: () => apiRequest<CapacityPlan>("/freelancer/capacity"),
  portfolio: () => apiList<PortfolioItem>("/freelancer/portfolio"),
  caseStudies: () => apiList<CaseStudy>("/freelancer/case-studies"),
  skills: () => apiList<SkillRecord>("/freelancer/skills"),
  reputation: () => apiRequest<Reputation>("/freelancer/reputation"),
  growth: () => apiRequest<GrowthPlan>("/freelancer/growth"),
  learning: () => apiRequest<LearningPlan>("/freelancer/learning"),
  retainers: () => apiList<Retainer>("/freelancer/retainers"),
  launchpad: () => apiRequest<LaunchpadState>("/freelancer/launchpad"),
  settings: () => apiRequest<FreelancerSettings>("/freelancer/settings"),
  saveSettings: (payload: FreelancerSettingsUpdate) =>
    apiRequest<FreelancerSettings>("/freelancer/settings", { method: "PATCH", body: payload }),
  ask: (payload: { prompt: string }) =>
    apiRequest<AgentMessage>("/freelancer/agent", { method: "POST", body: payload }),

  /* Growth OS (Spec 10) */
  profileStrength: () => apiRequest<ProfileStrength>("/freelancer/profile-strength"),
  entitlements: () => apiRequest<Entitlements>("/freelancer/entitlements"),
  proSubscribe: (interval: string) =>
    apiRequest<Entitlements>("/freelancer/pro/subscribe", { method: "POST", body: { interval } }),
  proCancel: () => apiRequest<Entitlements>("/freelancer/pro/cancel", { method: "POST" }),
  proProfileUrl: (slug: string) =>
    apiRequest<{ slug: string; previous: string }>("/freelancer/pro/profile-url", {
      method: "POST",
      body: { slug },
    }),
  reviewState: () => apiRequest<{ state: MentorState }>("/freelancer/review-requests"),
  requestReview: (proposalId: string) =>
    apiRequest<ReviewRequest>("/freelancer/review-requests", { method: "POST", body: { proposalId } }),
  reviewQueue: () => apiRequest<{ results: ReviewRequest[] }>("/freelancer/review-queue"),
  answerReview: (id: string, comment: string) =>
    apiRequest<ReviewRequest>(`/freelancer/review-queue/${id}/answer`, {
      method: "POST",
      body: { comment },
    }),
  savedSearches: () => apiList<SavedSearch>("/freelancer/saved-searches"),
  saveSearch: (payload: Pick<SavedSearch, "name" | "filters" | "alertMode">) =>
    apiRequest<SavedSearch>("/freelancer/saved-searches", { method: "POST", body: payload }),
  updateSavedSearch: (id: string, payload: Partial<Pick<SavedSearch, "active" | "alertMode">>) =>
    apiRequest<SavedSearch>(`/freelancer/saved-searches/${id}`, { method: "PATCH", body: payload }),
  deleteSavedSearch: (id: string) =>
    apiRequest<{ deleted: boolean }>(`/freelancer/saved-searches/${id}`, { method: "DELETE" }),
  pricingStats: (requestId: string) =>
    apiRequest<PricingStat>("/freelancer/pricing-stats", { query: { requestId } }),
  importPortfolio: (payload: { url: string; save: boolean }) =>
    apiRequest<PortfolioImportPreview | PortfolioItem>("/freelancer/portfolio/import", {
      method: "POST",
      body: payload,
    }),
  createDraftProposal: (payload: {
    requestId: string;
    coverLetter: string;
    price?: string;
    currency?: string;
    timeline?: string;
  }) => apiRequest<ProposalDoc>("/freelancer/proposals", { method: "POST", body: payload }),
  saveLead: (id: string | null, payload: Record<string, unknown>) =>
    id
      ? apiRequest<Lead>(`/freelancer/leads/${id}`, { method: "PATCH", body: payload })
      : apiRequest<Lead>("/freelancer/leads/create", { method: "POST", body: payload }),
  deleteLead: (id: string) => apiRequest<{ deleted: boolean }>(`/freelancer/leads/${id}`, { method: "DELETE" }),
  saveClient: (id: string | null, payload: Record<string, unknown>) =>
    id
      ? apiRequest<ClientRecord>(`/freelancer/clients/${id}`, { method: "PATCH", body: payload })
      : apiRequest<ClientRecord>("/freelancer/clients/create", { method: "POST", body: payload }),
  deleteClient: (id: string) => apiRequest<{ deleted: boolean }>(`/freelancer/clients/${id}`, { method: "DELETE" }),
  earningsSummary: () => apiRequest<EarningsSummary>("/freelancer/earnings/summary"),
  earningsCsv: (year: number) =>
    apiRequest<{ filename: string; csv: string }>("/freelancer/earnings/export", {
      query: { year, format: "json" },
    }),
  paymentLinks: () => apiRequest<{ results: PaymentLinkRow[] }>("/finance/payment-links"),
  createPaymentLink: (payload: { title: string; amount: string; description?: string; clientEmail?: string }) =>
    apiRequest<PaymentLinkRow>("/finance/payment-links", { method: "POST", body: payload }),
  /** Invoice a client who has no account (Spec 10 task 9). Returns the invoice and its payment link. */
  createOffPlatformInvoice: (payload: {
    clientName: string;
    title: string;
    amount: string;
    clientEmail?: string;
    description?: string;
    dueDate?: string;
  }) =>
    apiRequest<{ invoice: Invoice; link: PaymentLinkRow }>("/freelancer/invoices", { method: "POST", body: payload }),
};

/* ------------------------------ operational OS ----------------------------- */

export const orgService = {
  section: (persona: OrgPersona, key: string) =>
    apiRequest<OrgSection>(`/org/sections/${persona}/${key}`),
  requests: () => apiList<ClientRequest>("/org/requests"),
  request: (id: string) => apiRequest<ClientRequest>(`/org/requests/${id}`),
  answerClarification: (payload: { id: string; questionId: string; answer: string }) =>
    apiRequest<ClientRequest>("/org/request-answer", { method: "POST", body: payload }),
  projects: () => apiList<ProjectWorkspace>("/org/projects"),
  project: (id: string) => apiRequest<ProjectWorkspace>(`/org/projects/${id}`),
  disputes: () => apiList<Dispute>("/org/disputes"),
  openDispute: (payload: { project: string; reason: string }) =>
    apiRequest<Dispute>("/org/dispute-open", { method: "POST", body: payload }),
  integrations: () => apiList<Integration>("/org/integrations"),
  toggleIntegration: (payload: { id: string }) =>
    apiRequest<Integration>("/org/integrations/toggle", { method: "POST", body: payload }),
  members: () => apiList<OrgMember>("/org/members"),
  inviteMember: (payload: { name: string; email: string; role: OrgMember["role"]; department: string; team: string }) =>
    apiRequest<OrgMember>("/org/members/invite", { method: "POST", body: payload }),
  org: () => apiRequest<{ departments: string[]; teams: string[]; workspaces: Workspace[] }>("/org/org"),
  procurement: () => apiRequest<Procurement>("/org/procurement"),
};

/* ------------------------- Business OS (Spec 11 req 4) ------------------------ */

const orgPath = (org: string) => `/organizations/${encodeURIComponent(org)}`;

export const businessService = {
  memberships: () => apiList<Membership>("/memberships"),
  policies: (org: string) =>
    apiRequest<{ results: ApprovalPolicy[] }>(`/organizations/${encodeURIComponent(org)}/approval-policies`),
  createPolicy: (org: string, body: { threshold: string; currency: string; approverRoles: string[] }) =>
    apiRequest<ApprovalPolicy>(`/organizations/${encodeURIComponent(org)}/approval-policies`, { method: "POST", body }),
  disablePolicy: (org: string, id: string) =>
    apiRequest<null>(`/organizations/${encodeURIComponent(org)}/approval-policies/${encodeURIComponent(id)}`, {
      method: "DELETE",
    }),
  approvals: (org: string) =>
    apiRequest<{ results: ApprovalRequest[] }>(`/organizations/${encodeURIComponent(org)}/approvals`),
  approve: (id: string, note: string) =>
    apiRequest<ApprovalRequest>(`/approvals/${encodeURIComponent(id)}/approve`, { method: "POST", body: { note } }),
  reject: (id: string, note: string) =>
    apiRequest<ApprovalRequest>(`/approvals/${encodeURIComponent(id)}/reject`, { method: "POST", body: { note } }),
  budgets: (org: string) =>
    apiRequest<{ results: BudgetStatus[] }>(`/organizations/${encodeURIComponent(org)}/budgets`),
  createBudget: (
    org: string,
    body: { name: string; amount: string; currency: string; period: string; alertPct: number; hardStop: boolean },
  ) => apiRequest<BudgetStatus>(`/organizations/${encodeURIComponent(org)}/budgets`, { method: "POST", body }),
  spend: (org: string) => apiRequest<SpendAnalytics>(`/organizations/${encodeURIComponent(org)}/spend`),
  pool: (org: string) => apiRequest<{ results: PoolEntry[] }>(`/organizations/${encodeURIComponent(org)}/private-pool`),
  addToPool: (org: string, body: { providerId: string; tags: string[] }) =>
    apiRequest<PoolEntry>(`/organizations/${encodeURIComponent(org)}/private-pool`, { method: "POST", body }),
  removeFromPool: (org: string, id: string) =>
    apiRequest<null>(`/organizations/${encodeURIComponent(org)}/private-pool/${encodeURIComponent(id)}`, {
      method: "DELETE",
    }),
  poolSearch: (org: string, q: string) =>
    apiRequest<{ results: PoolSearchResult[]; poolSize: number }>(
      `/organizations/${encodeURIComponent(org)}/private-pool/search`,
      { query: { q } },
    ),
  consolidatedInvoice: (org: string, year: number, month: number) =>
    apiRequest<ConsolidatedInvoice>(`/finance/org/${encodeURIComponent(org)}/consolidated-invoice`, {
      query: { year: String(year), month: String(month) },
    }),
};

/** CSV paths, fetched with the session credential (see http-transport downloadAuthed). */
export const businessDownloads = {
  spendCsv: (org: string) => `${orgPath(org)}/spend.csv`,
  invoiceCsv: (org: string, year: number, month: number) =>
    `/finance/org/${encodeURIComponent(org)}/consolidated-invoice?year=${year}&month=${month}&export=csv`,
};

/* --------------------------- shared platform layer ------------------------- */

export const platformService = {
  conversations: () => apiList<Conversation>("/platform/conversations"),
  thread: (id: string, query?: { before?: number; limit?: number }) =>
    apiRequest<ConversationThread>(`/platform/thread/${id}`, query ? { query } : {}),
  postMessage: (id: string, payload: { body: string; replyTo?: string; attachments?: string[] }) =>
    apiRequest<ChatMessage>(`/platform/thread/${id}`, { method: "POST", body: payload }),
  editMessage: (id: string, messageId: string, body: string) =>
    apiRequest<ChatMessage>(`/platform/thread/${id}/messages/${messageId}`, {
      method: "PATCH",
      body: { body },
    }),
  deleteMessage: (id: string, messageId: string) =>
    apiRequest<ChatMessage>(`/platform/thread/${id}/messages/${messageId}`, { method: "DELETE" }),
  /** What a reconnecting client missed in one conversation (Spec 07). */
  missed: (conversation: string, afterSeq: number, since?: string) =>
    apiRequest<MissedEvents>("/realtime/missed", {
      query: { conversation, after_seq: afterSeq, ...(since ? { since } : {}) },
    }),
  unread: () => apiRequest<UnreadCounts>("/platform/unread"),
  notifications: () => apiList<PlatformNotification>("/platform/notifications"),
  updateNotification: (payload: { id: string; read?: boolean; archived?: boolean }) =>
    apiRequest<PlatformNotification>("/platform/notification-update", { method: "POST", body: payload }),
  readAllNotifications: () =>
    apiRequest<{ results: PlatformNotification[] }>("/platform/notification-read-all", { method: "POST", body: {} }),
  notificationPreferences: () => apiRequest<NotificationPreferences>("/platform/notification-preferences"),
  saveNotificationPreferences: (payload: Partial<NotificationPreferences>) =>
    apiRequest<NotificationPreferences>("/platform/notification-preferences", { method: "POST", body: payload }),
  calendar: () => apiRequest<CalendarData>("/platform/calendar"),
  documents: () => apiRequest<DocumentsData>("/platform/documents"),
  dataRoom: () => apiRequest<DataRoom>("/platform/data-room"),
  finance: () => apiRequest<FinanceOverview>("/platform/finance"),
  financeRows: (kind: "invoices" | "payments" | "payouts" | "refunds" | "credits" | "history") =>
    apiList<FinanceRow>(`/platform/${kind}`),
  contracts: () => apiList<PlatformContract>("/platform/contracts"),
  contract: (id: string) => apiRequest<PlatformContract>(`/platform/contract/${id}`),
  trust: () => apiRequest<TrustProfile>("/platform/trust"),
  reviewSubjects: () => apiList<ReviewSubject>("/platform/reviews"),
  submitReview: (payload: Record<string, unknown>) =>
    apiRequest<{ id: string; submittedAt: string; status: string }>("/platform/review-submit", {
      method: "POST",
      body: payload,
    }),
  support: () => apiRequest<SupportData>("/platform/support"),
  openTicket: (payload: { subject: string; category: string; priority: string; body: string }) =>
    apiRequest<SupportTicket>("/platform/ticket-open", { method: "POST", body: payload }),
  profileSettings: () => apiRequest<ProfileSettings>("/platform/profile-settings"),
  saveProfileSettings: (payload: Partial<ProfileSettings>) =>
    apiRequest<ProfileSettings>("/platform/profile-settings", { method: "POST", body: payload }),
  privacy: () => apiRequest<PrivacySettings>("/platform/privacy"),
  savePrivacy: (payload: Partial<PrivacySettings>) =>
    apiRequest<PrivacySettings>("/platform/privacy", { method: "POST", body: payload }),
  aiMemory: () => apiRequest<AIMemorySettings>("/platform/ai-memory"),
  saveAIMemory: (payload: Partial<AIMemorySettings>) =>
    apiRequest<AIMemorySettings>("/platform/ai-memory", { method: "POST", body: payload }),
  forgetMemory: (payload: { id: string }) =>
    apiRequest<AIMemorySettings>("/platform/memory-forget", { method: "POST", body: payload }),
  systemStatus: () => apiRequest<SystemStatus>("/platform/system-status"),
};
