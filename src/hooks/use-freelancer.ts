/** Query + mutation hooks for the freelancer operating system. UI never fetches directly. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { freelancerService } from "@/services";
import type { AvailabilityPlan, FreelancerService } from "@/types/freelancer";

export const freelancerKeys = {
  overview: ["freelancer", "overview"] as const,
  opportunities: ["freelancer", "opportunities"] as const,
  matchPreferences: ["freelancer", "match-preferences"] as const,
  services: ["freelancer", "services"] as const,
  service: (id: string) => ["freelancer", "services", id] as const,
  proposals: ["freelancer", "proposals"] as const,
  projects: ["freelancer", "projects"] as const,
  project: (id: string) => ["freelancer", "projects", id] as const,
  leads: ["freelancer", "leads"] as const,
  clients: ["freelancer", "clients"] as const,
  invoices: ["freelancer", "invoices"] as const,
  earnings: ["freelancer", "earnings"] as const,
  analytics: ["freelancer", "analytics"] as const,
  availability: ["freelancer", "availability"] as const,
  capacity: ["freelancer", "capacity"] as const,
  portfolio: ["freelancer", "portfolio"] as const,
  caseStudies: ["freelancer", "case-studies"] as const,
  skills: ["freelancer", "skills"] as const,
  reputation: ["freelancer", "reputation"] as const,
  growth: ["freelancer", "growth"] as const,
  learning: ["freelancer", "learning"] as const,
  retainers: ["freelancer", "retainers"] as const,
  launchpad: ["freelancer", "launchpad"] as const,
  settings: ["freelancer", "settings"] as const,
  strength: ["freelancer", "profile-strength"] as const,
  entitlements: ["freelancer", "entitlements"] as const,
  savedSearches: ["freelancer", "saved-searches"] as const,
  pricingStats: (requestId: string) => ["freelancer", "pricing-stats", requestId] as const,
  earningsSummary: ["freelancer", "earnings-summary"] as const,
  paymentLinks: ["freelancer", "payment-links"] as const,
};


export const useFreelancerOverview = () =>
  useQuery({ queryKey: freelancerKeys.overview, queryFn: freelancerService.overview });

export const useOpportunityFeed = () =>
  useQuery({ queryKey: freelancerKeys.opportunities, queryFn: freelancerService.opportunities });

export const useMatchPreferences = () =>
  useQuery({ queryKey: freelancerKeys.matchPreferences, queryFn: freelancerService.matchPreferences });

export const useOpportunityAction = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: freelancerService.opportunityAction,
    onSuccess: () => void qc.invalidateQueries({ queryKey: freelancerKeys.opportunities }),
  });
};

export const useFreelancerServices = () =>
  useQuery({ queryKey: freelancerKeys.services, queryFn: freelancerService.services });

export const useFreelancerServiceDetail = (id: string) =>
  useQuery({ queryKey: freelancerKeys.service(id), queryFn: () => freelancerService.service(id) });

export const useSaveService = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: Partial<FreelancerService>) => freelancerService.saveService(payload),
    onSuccess: () => void qc.invalidateQueries({ queryKey: freelancerKeys.services }),
  });
};

export const usePricingIntelligence = () => useMutation({ mutationFn: freelancerService.pricing });

export const useProposals = () =>
  useQuery({ queryKey: freelancerKeys.proposals, queryFn: freelancerService.proposals });

export const useSendProposal = () => {
  const client = useQueryClient();
  return useMutation({
    mutationFn: freelancerService.sendProposal,
    onSuccess: () => client.invalidateQueries({ queryKey: freelancerKeys.proposals }),
  });
};

export const useWithdrawProposal = () => {
  const client = useQueryClient();
  return useMutation({
    mutationFn: freelancerService.withdrawProposal,
    onSuccess: () => client.invalidateQueries({ queryKey: freelancerKeys.proposals }),
  });
};

export const useGenerateProposal = () => useMutation({ mutationFn: freelancerService.generateProposal });

export const useFreelancerProjects = () =>
  useQuery({ queryKey: freelancerKeys.projects, queryFn: freelancerService.projects });

export const useFreelancerProject = (id: string) =>
  useQuery({ queryKey: freelancerKeys.project(id), queryFn: () => freelancerService.project(id) });

export const useLeads = () =>
  useQuery({ queryKey: freelancerKeys.leads, queryFn: freelancerService.leads });

export const useFreelancerClients = () =>
  useQuery({ queryKey: freelancerKeys.clients, queryFn: freelancerService.clients });

export const useInvoices = () =>
  useQuery({ queryKey: freelancerKeys.invoices, queryFn: freelancerService.invoices });

export const useEarnings = () =>
  useQuery({ queryKey: freelancerKeys.earnings, queryFn: freelancerService.earnings });

export const useFreelancerAnalytics = () =>
  useQuery({ queryKey: freelancerKeys.analytics, queryFn: freelancerService.analytics });

export const useAvailability = () =>
  useQuery({ queryKey: freelancerKeys.availability, queryFn: freelancerService.availability });

export const useSaveAvailability = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: Partial<AvailabilityPlan>) => freelancerService.saveAvailability(payload),
    onSuccess: (data) => qc.setQueryData(freelancerKeys.availability, data),
  });
};

export const useCapacity = () =>
  useQuery({ queryKey: freelancerKeys.capacity, queryFn: freelancerService.capacity });

export const usePortfolio = () =>
  useQuery({ queryKey: freelancerKeys.portfolio, queryFn: freelancerService.portfolio });

export const useCaseStudies = () =>
  useQuery({ queryKey: freelancerKeys.caseStudies, queryFn: freelancerService.caseStudies });

export const useSkillRecords = () =>
  useQuery({ queryKey: freelancerKeys.skills, queryFn: freelancerService.skills });

export const useReputation = () =>
  useQuery({ queryKey: freelancerKeys.reputation, queryFn: freelancerService.reputation });

export const useGrowthPlan = () =>
  useQuery({ queryKey: freelancerKeys.growth, queryFn: freelancerService.growth });

export const useLearningPlan = () =>
  useQuery({ queryKey: freelancerKeys.learning, queryFn: freelancerService.learning });

export const useRetainers = () =>
  useQuery({ queryKey: freelancerKeys.retainers, queryFn: freelancerService.retainers });

export const useLaunchpad = () =>
  useQuery({ queryKey: freelancerKeys.launchpad, queryFn: freelancerService.launchpad });

export const useFreelancerSettings = () =>
  useQuery({ queryKey: freelancerKeys.settings, queryFn: freelancerService.settings });

export function useSaveFreelancerSettings() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: freelancerService.saveSettings,
    onSuccess: (data) => qc.setQueryData(freelancerKeys.settings, data),
  });
}

export const useFreelancerAgent = () => useMutation({ mutationFn: freelancerService.ask });

/* ------------------------------ growth OS (Spec 10) ------------------------------ */

export const useProfileStrength = () =>
  useQuery({ queryKey: freelancerKeys.strength, queryFn: freelancerService.profileStrength });

export const useEntitlements = () =>
  useQuery({ queryKey: freelancerKeys.entitlements, queryFn: freelancerService.entitlements });

export const useProSubscribe = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: freelancerService.proSubscribe,
    onSuccess: () => void qc.invalidateQueries({ queryKey: freelancerKeys.entitlements }),
  });
};

export const useProCancel = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: freelancerService.proCancel,
    onSuccess: () => void qc.invalidateQueries({ queryKey: freelancerKeys.entitlements }),
  });
};

export const useProProfileUrl = () => useMutation({ mutationFn: freelancerService.proProfileUrl });

export const useReviewQueue = (enabled: boolean) =>
  useQuery({
    queryKey: ["freelancer", "review-queue"] as const,
    queryFn: freelancerService.reviewQueue,
    enabled,
  });

export const useRequestReview = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: freelancerService.requestReview,
    onSuccess: () => void qc.invalidateQueries({ queryKey: freelancerKeys.launchpad }),
  });
};

export const useAnswerReview = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (v: { id: string; comment: string }) =>
      freelancerService.answerReview(v.id, v.comment),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["freelancer", "review-queue"] }),
  });
};

export const useSavedSearches = () =>
  useQuery({ queryKey: freelancerKeys.savedSearches, queryFn: freelancerService.savedSearches });

export const useSaveSearch = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: freelancerService.saveSearch,
    onSuccess: () => void qc.invalidateQueries({ queryKey: freelancerKeys.savedSearches }),
  });
};

export const useUpdateSavedSearch = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (v: { id: string; active?: boolean; alertMode?: "instant" | "digest" }) =>
      freelancerService.updateSavedSearch(v.id, {
        ...(v.active === undefined ? {} : { active: v.active }),
        ...(v.alertMode === undefined ? {} : { alertMode: v.alertMode }),
      }),
    onSuccess: () => void qc.invalidateQueries({ queryKey: freelancerKeys.savedSearches }),
  });
};

export const useDeleteSavedSearch = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: freelancerService.deleteSavedSearch,
    onSuccess: () => void qc.invalidateQueries({ queryKey: freelancerKeys.savedSearches }),
  });
};

export const usePricingStats = (requestId: string | null) =>
  useQuery({
    queryKey: freelancerKeys.pricingStats(requestId ?? ""),
    queryFn: () => freelancerService.pricingStats(requestId as string),
    enabled: Boolean(requestId),
  });

export const useImportPortfolio = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: freelancerService.importPortfolio,
    onSuccess: (_data, vars) => {
      if (vars.save) void qc.invalidateQueries({ queryKey: freelancerKeys.portfolio });
    },
  });
};

export const useCreateDraftProposal = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: freelancerService.createDraftProposal,
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: freelancerKeys.proposals });
      void qc.invalidateQueries({ queryKey: freelancerKeys.entitlements });
    },
  });
};

export const useSaveLead = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (v: { id: string | null; data: Record<string, unknown> }) =>
      freelancerService.saveLead(v.id, v.data),
    onSuccess: () => void qc.invalidateQueries({ queryKey: freelancerKeys.leads }),
  });
};

export const useDeleteLead = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: freelancerService.deleteLead,
    onSuccess: () => void qc.invalidateQueries({ queryKey: freelancerKeys.leads }),
  });
};

export const useSaveClient = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (v: { id: string | null; data: Record<string, unknown> }) =>
      freelancerService.saveClient(v.id, v.data),
    onSuccess: () => void qc.invalidateQueries({ queryKey: freelancerKeys.clients }),
  });
};

export const useDeleteClient = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: freelancerService.deleteClient,
    onSuccess: () => void qc.invalidateQueries({ queryKey: freelancerKeys.clients }),
  });
};

export const useEarningsSummary = () =>
  useQuery({ queryKey: freelancerKeys.earningsSummary, queryFn: freelancerService.earningsSummary });

export const usePaymentLinks = () =>
  useQuery({ queryKey: freelancerKeys.paymentLinks, queryFn: freelancerService.paymentLinks });

export const useCreatePaymentLink = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: freelancerService.createPaymentLink,
    onSuccess: () => void qc.invalidateQueries({ queryKey: freelancerKeys.paymentLinks }),
  });
};

export const useCreateOffPlatformInvoice = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: freelancerService.createOffPlatformInvoice,
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: freelancerKeys.invoices });
      void qc.invalidateQueries({ queryKey: freelancerKeys.paymentLinks });
    },
  });
};
