import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  aiService,
  consultationService,
  engagementService,
  offeringService,
  discoveryService,
  catalogService,
  notificationService,
  opportunityService,
  projectService,
  talentService,
  type ListParams,
  type ProviderFilters,
} from "@/services";
import type { DiscoveryFilters } from "@/types/discovery";
import type {
  ExtractedBrief,
  MatchCandidate,
  RoutePathId,
  SolutionBlueprint,
} from "@/types/engagement";

export const queryKeys = {
  talentProfile: (slug: string) => ["offering", "talent", slug] as const,
  serviceOffering: (slug: string) => ["offering", "service", slug] as const,
  solutionOffering: (slug: string) => ["offering", "solution", slug] as const,
  teamProfile: (slug: string) => ["offering", "team", slug] as const,
  expertProfile: (slug: string) => ["offering", "expert", slug] as const,
  consultationOutcome: (ref: string) => ["consultation", ref] as const,
  discovery: (f: DiscoveryFilters) => ["discovery", f] as const,
  talent: (filters: ProviderFilters) => ["talent", filters] as const,
  talentDetail: (id: string) => ["talent", "detail", id] as const,
  reviews: (p: ListParams) => ["reviews", p] as const,
  proofOfWork: (p: ListParams) => ["proof-of-work", p] as const,
  services: (p: ListParams) => ["services", p] as const,
  solutions: (p: ListParams) => ["solutions", p] as const,
  teams: (p: ListParams) => ["teams", p] as const,
  projects: (p: ListParams) => ["projects", p] as const,
  projectDetail: (id: string) => ["projects", "detail", id] as const,
  activity: (p: ListParams) => ["activity", p] as const,
  contracts: (p: ListParams) => ["contracts", p] as const,
  notifications: (p: ListParams) => ["notifications", p] as const,
  aiSuggestions: (p: ListParams) => ["ai", "suggestions", p] as const,
  aiMessages: () => ["ai", "messages"] as const,
  opportunities: (p: ListParams) => ["opportunities", p] as const,
};

const noRetry = { retry: false } as const;

export const useDiscoverySearch = (filters: DiscoveryFilters) =>
  useQuery({
    queryKey: queryKeys.discovery(filters),
    queryFn: () => discoveryService.search(filters),
    placeholderData: (prev) => prev,
    ...noRetry,
  });

export const useTalentProfile = (slug: string) =>
  useQuery({ queryKey: queryKeys.talentProfile(slug), queryFn: () => offeringService.talent(slug), ...noRetry });

export const useServiceOffering = (slug: string) =>
  useQuery({ queryKey: queryKeys.serviceOffering(slug), queryFn: () => offeringService.service(slug), ...noRetry });

export const useSolutionOffering = (slug: string) =>
  useQuery({ queryKey: queryKeys.solutionOffering(slug), queryFn: () => offeringService.solution(slug), ...noRetry });

export const useTeamProfile = (slug: string) =>
  useQuery({ queryKey: queryKeys.teamProfile(slug), queryFn: () => offeringService.team(slug), ...noRetry });

export const useExpertProfile = (slug: string) =>
  useQuery({ queryKey: queryKeys.expertProfile(slug), queryFn: () => offeringService.expert(slug), ...noRetry });

export const useConsultationOutcome = (reference: string) =>
  useQuery({
    queryKey: queryKeys.consultationOutcome(reference),
    queryFn: () => consultationService.outcome(reference),
    ...noRetry,
  });

export const useCreateBooking = () =>
  useMutation({ mutationFn: consultationService.book });

export const useTalent = (filters: ProviderFilters = {}) =>
  useQuery({ queryKey: queryKeys.talent(filters), queryFn: () => talentService.list(filters), ...noRetry });

export const useTalentDetail = (id: string) =>
  useQuery({ queryKey: queryKeys.talentDetail(id), queryFn: () => talentService.detail(id), ...noRetry });

export const useReviews = (p: ListParams = {}) =>
  useQuery({ queryKey: queryKeys.reviews(p), queryFn: () => talentService.reviews(p), ...noRetry });

export const useProofOfWork = (p: ListParams = {}) =>
  useQuery({ queryKey: queryKeys.proofOfWork(p), queryFn: () => talentService.proofOfWork(p), ...noRetry });

export const useServices = (p: ListParams = {}) =>
  useQuery({ queryKey: queryKeys.services(p), queryFn: () => catalogService.services(p), ...noRetry });

export const useSolutions = (p: ListParams = {}) =>
  useQuery({ queryKey: queryKeys.solutions(p), queryFn: () => catalogService.solutions(p), ...noRetry });

export const useTeams = (p: ListParams = {}) =>
  useQuery({ queryKey: queryKeys.teams(p), queryFn: () => catalogService.teams(p), ...noRetry });

export const useProjects = (p: ListParams = {}) =>
  useQuery({ queryKey: queryKeys.projects(p), queryFn: () => projectService.list(p), ...noRetry });

export const useProjectDetail = (id: string) =>
  useQuery({ queryKey: queryKeys.projectDetail(id), queryFn: () => projectService.detail(id), ...noRetry });

export const useActivity = (p: ListParams = {}) =>
  useQuery({ queryKey: queryKeys.activity(p), queryFn: () => projectService.activity(p), ...noRetry });

export const useContracts = (p: ListParams = {}) =>
  useQuery({ queryKey: queryKeys.contracts(p), queryFn: () => projectService.contracts(p), ...noRetry });

export const useNotifications = (p: ListParams = {}) =>
  useQuery({
    queryKey: queryKeys.notifications(p),
    queryFn: () => notificationService.list(p),
    ...noRetry,
  });

export const useAISuggestions = (p: ListParams = {}) =>
  useQuery({ queryKey: queryKeys.aiSuggestions(p), queryFn: () => aiService.suggestions(p), ...noRetry });

export const useAIMessages = () =>
  useQuery({ queryKey: queryKeys.aiMessages(), queryFn: () => aiService.messages(), ...noRetry });

export const useOpportunities = (p: ListParams = {}) =>
  useQuery({
    queryKey: queryKeys.opportunities(p),
    queryFn: () => opportunityService.list(p),
    ...noRetry,
  });

export function useAIReply() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (prompt: string) => aiService.reply(prompt),
    onSuccess: () => qc.invalidateQueries({ queryKey: queryKeys.aiMessages() }),
  });
}

/* ------------------------------------------------------------------ */
/* Problem → engagement journey                                        */
/* ------------------------------------------------------------------ */

export const useAnalyzeBrief = () =>
  useMutation({ mutationFn: engagementService.analyze });

export const useDiscoveryReply = () => useMutation({ mutationFn: engagementService.reply });

export const useRoutingOptions = (brief: ExtractedBrief | null) =>
  useQuery({
    queryKey: ["engagement", "route", brief?.goal ?? "none", brief?.priority ?? ""],
    queryFn: () => engagementService.route({ brief: brief as ExtractedBrief }),
    enabled: Boolean(brief),
    ...noRetry,
  });

export const useBlueprint = (brief: ExtractedBrief | null, path: RoutePathId | null) =>
  useQuery({
    queryKey: ["engagement", "blueprint", brief?.goal ?? "none", path ?? "none"],
    queryFn: () => engagementService.blueprint({ brief: brief as ExtractedBrief, path: path as RoutePathId }),
    enabled: Boolean(brief && path),
    ...noRetry,
  });

export const useMatches = (brief: ExtractedBrief | null, path: RoutePathId | null) =>
  useQuery({
    queryKey: ["engagement", "matches", brief?.goal ?? "none", path ?? "none"],
    queryFn: () => engagementService.matches({ brief: brief as ExtractedBrief, path: path as RoutePathId }),
    enabled: Boolean(brief && path),
    ...noRetry,
  });

export const useInterviewKit = (candidate: MatchCandidate | null, brief: ExtractedBrief | null) =>
  useQuery({
    queryKey: ["engagement", "interview", candidate?.id ?? "none"],
    queryFn: () =>
      engagementService.interview({ candidate: candidate as MatchCandidate, brief: brief as ExtractedBrief }),
    enabled: Boolean(candidate && brief),
    ...noRetry,
  });

export const useProposalDraft = (
  candidate: MatchCandidate | null,
  brief: ExtractedBrief | null,
  blueprint: SolutionBlueprint | null,
) =>
  useQuery({
    queryKey: ["engagement", "proposal", candidate?.id ?? "none", blueprint?.id ?? "none"],
    queryFn: () =>
      engagementService.proposal({
        candidate: candidate as MatchCandidate,
        brief: brief as ExtractedBrief,
        blueprint: blueprint as SolutionBlueprint,
      }),
    enabled: Boolean(candidate && brief && blueprint),
    ...noRetry,
  });

export const useCreateQuote = () => useMutation({ mutationFn: engagementService.quote });
export const useCreateContract = () => useMutation({ mutationFn: engagementService.contract });
export const useCreateCheckout = () => useMutation({ mutationFn: engagementService.checkout });
export const useFundProject = () => useMutation({ mutationFn: engagementService.fund });
