/** Query + mutation hooks for Client OS, Business OS and Enterprise Workforce OS. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { orgService } from "@/services";
import type { OrgMember, OrgPersona } from "@/types/org";

export const orgKeys = {
  section: (persona: OrgPersona, key: string) => ["org", "section", persona, key] as const,
  requests: ["org", "requests"] as const,
  request: (id: string) => ["org", "requests", id] as const,
  projects: ["org", "projects"] as const,
  project: (id: string) => ["org", "projects", id] as const,
  disputes: ["org", "disputes"] as const,
  integrations: ["org", "integrations"] as const,
  members: ["org", "members"] as const,
  org: ["org", "org"] as const,
  procurement: ["org", "procurement"] as const,
};

const noRetry = { retry: false } as const;

export const useOrgSection = (persona: OrgPersona, key: string) =>
  useQuery({ queryKey: orgKeys.section(persona, key), queryFn: () => orgService.section(persona, key), ...noRetry });

export const useOrgRequests = () =>
  useQuery({ queryKey: orgKeys.requests, queryFn: orgService.requests, ...noRetry });

export const useOrgRequest = (id: string) =>
  useQuery({ queryKey: orgKeys.request(id), queryFn: () => orgService.request(id), ...noRetry });

export const useAnswerClarification = (id: string) => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: orgService.answerClarification,
    onSuccess: (data) => qc.setQueryData(orgKeys.request(id), data),
  });
};

export const useProjectWorkspace = (id: string) =>
  useQuery({ queryKey: orgKeys.project(id), queryFn: () => orgService.project(id), ...noRetry });

export const useDisputes = () =>
  useQuery({ queryKey: orgKeys.disputes, queryFn: orgService.disputes, ...noRetry });

export const useOpenDispute = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: orgService.openDispute,
    onSuccess: () => void qc.invalidateQueries({ queryKey: orgKeys.disputes }),
  });
};

export const useIntegrations = () =>
  useQuery({ queryKey: orgKeys.integrations, queryFn: orgService.integrations, ...noRetry });

export const useToggleIntegration = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: orgService.toggleIntegration,
    onSuccess: () => void qc.invalidateQueries({ queryKey: orgKeys.integrations }),
  });
};

export const useOrgMembers = () =>
  useQuery({ queryKey: orgKeys.members, queryFn: orgService.members, ...noRetry });

export const useInviteMember = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: { name: string; email: string; role: OrgMember["role"]; department: string; team: string }) =>
      orgService.inviteMember(payload),
    onSuccess: () => void qc.invalidateQueries({ queryKey: orgKeys.members }),
  });
};

export const useOrgDirectory = () => useQuery({ queryKey: orgKeys.org, queryFn: orgService.org, ...noRetry });

export const useProcurement = () =>
  useQuery({ queryKey: orgKeys.procurement, queryFn: orgService.procurement, ...noRetry });
