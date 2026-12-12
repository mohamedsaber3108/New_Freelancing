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
};

const noRetry = { retry: false } as const;

export const useFreelancerOverview = () =>
  useQuery({ queryKey: freelancerKeys.overview, queryFn: freelancerService.overview, ...noRetry });

export const useOpportunityFeed = () =>
  useQuery({ queryKey: freelancerKeys.opportunities, queryFn: freelancerService.opportunities, ...noRetry });

export const useMatchPreferences = () =>
  useQuery({ queryKey: freelancerKeys.matchPreferences, queryFn: freelancerService.matchPreferences, ...noRetry });

export const useOpportunityAction = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: freelancerService.opportunityAction,
    onSuccess: () => void qc.invalidateQueries({ queryKey: freelancerKeys.opportunities }),
  });
};

export const useFreelancerServices = () =>
  useQuery({ queryKey: freelancerKeys.services, queryFn: freelancerService.services, ...noRetry });

export const useFreelancerServiceDetail = (id: string) =>
  useQuery({ queryKey: freelancerKeys.service(id), queryFn: () => freelancerService.service(id), ...noRetry });

export const useSaveService = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: Partial<FreelancerService>) => freelancerService.saveService(payload),
    onSuccess: () => void qc.invalidateQueries({ queryKey: freelancerKeys.services }),
  });
};

export const usePricingIntelligence = () => useMutation({ mutationFn: freelancerService.pricing });

export const useProposals = () =>
  useQuery({ queryKey: freelancerKeys.proposals, queryFn: freelancerService.proposals, ...noRetry });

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
  useQuery({ queryKey: freelancerKeys.projects, queryFn: freelancerService.projects, ...noRetry });

export const useFreelancerProject = (id: string) =>
  useQuery({ queryKey: freelancerKeys.project(id), queryFn: () => freelancerService.project(id), ...noRetry });

export const useLeads = () =>
  useQuery({ queryKey: freelancerKeys.leads, queryFn: freelancerService.leads, ...noRetry });

export const useFreelancerClients = () =>
  useQuery({ queryKey: freelancerKeys.clients, queryFn: freelancerService.clients, ...noRetry });

export const useInvoices = () =>
  useQuery({ queryKey: freelancerKeys.invoices, queryFn: freelancerService.invoices, ...noRetry });

export const useEarnings = () =>
  useQuery({ queryKey: freelancerKeys.earnings, queryFn: freelancerService.earnings, ...noRetry });

export const useFreelancerAnalytics = () =>
  useQuery({ queryKey: freelancerKeys.analytics, queryFn: freelancerService.analytics, ...noRetry });

export const useAvailability = () =>
  useQuery({ queryKey: freelancerKeys.availability, queryFn: freelancerService.availability, ...noRetry });

export const useSaveAvailability = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: Partial<AvailabilityPlan>) => freelancerService.saveAvailability(payload),
    onSuccess: (data) => qc.setQueryData(freelancerKeys.availability, data),
  });
};

export const useCapacity = () =>
  useQuery({ queryKey: freelancerKeys.capacity, queryFn: freelancerService.capacity, ...noRetry });

export const usePortfolio = () =>
  useQuery({ queryKey: freelancerKeys.portfolio, queryFn: freelancerService.portfolio, ...noRetry });

export const useCaseStudies = () =>
  useQuery({ queryKey: freelancerKeys.caseStudies, queryFn: freelancerService.caseStudies, ...noRetry });

export const useSkillRecords = () =>
  useQuery({ queryKey: freelancerKeys.skills, queryFn: freelancerService.skills, ...noRetry });

export const useReputation = () =>
  useQuery({ queryKey: freelancerKeys.reputation, queryFn: freelancerService.reputation, ...noRetry });

export const useGrowthPlan = () =>
  useQuery({ queryKey: freelancerKeys.growth, queryFn: freelancerService.growth, ...noRetry });

export const useLearningPlan = () =>
  useQuery({ queryKey: freelancerKeys.learning, queryFn: freelancerService.learning, ...noRetry });

export const useRetainers = () =>
  useQuery({ queryKey: freelancerKeys.retainers, queryFn: freelancerService.retainers, ...noRetry });

export const useLaunchpad = () =>
  useQuery({ queryKey: freelancerKeys.launchpad, queryFn: freelancerService.launchpad, ...noRetry });

export const useFreelancerSettings = () =>
  useQuery({ queryKey: freelancerKeys.settings, queryFn: freelancerService.settings, ...noRetry });

export function useSaveFreelancerSettings() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: freelancerService.saveSettings,
    onSuccess: (data) => qc.setQueryData(freelancerKeys.settings, data),
  });
}

export const useFreelancerAgent = () => useMutation({ mutationFn: freelancerService.ask });
