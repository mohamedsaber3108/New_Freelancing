/** Business OS hooks (Spec 11 req 4). Every call is scoped to the caller's primary organization. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { businessService } from "@/services";

const keys = {
  memberships: ["business", "memberships"] as const,
  scoped: (org: string, what: string) => ["business", org, what] as const,
};

/** The organization these pages act on: the primary membership, else the first one. */
export const useBusinessOrg = () =>
  useQuery({
    queryKey: keys.memberships,
    queryFn: businessService.memberships,
    select: (page) => {
      const active = page.results.filter((m) => m.status === "active");
      const pick = active.find((m) => m.is_primary) ?? active[0];
      return pick
        ? { id: pick.organization.id, name: pick.organization.name, role: pick.role }
        : null;
    },
  });

export const useApprovalPolicies = (org: string) =>
  useQuery({
    queryKey: keys.scoped(org, "policies"),
    queryFn: () => businessService.policies(org),
  });

export const useApprovalRequests = (org: string) =>
  useQuery({
    queryKey: keys.scoped(org, "approvals"),
    queryFn: () => businessService.approvals(org),
  });

export const useCreatePolicy = (org: string) => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { threshold: string; currency: string; approverRoles: string[] }) =>
      businessService.createPolicy(org, body),
    onSuccess: () => void qc.invalidateQueries({ queryKey: keys.scoped(org, "policies") }),
  });
};

export const useDisablePolicy = (org: string) => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => businessService.disablePolicy(org, id),
    onSuccess: () => void qc.invalidateQueries({ queryKey: keys.scoped(org, "policies") }),
  });
};

export const useDecideApproval = (org: string) => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, approve, note }: { id: string; approve: boolean; note: string }) =>
      approve ? businessService.approve(id, note) : businessService.reject(id, note),
    onSuccess: () => void qc.invalidateQueries({ queryKey: keys.scoped(org, "approvals") }),
  });
};

export const useBudgets = (org: string) =>
  useQuery({ queryKey: keys.scoped(org, "budgets"), queryFn: () => businessService.budgets(org) });

export const useCreateBudget = (org: string) => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: {
      name: string;
      amount: string;
      currency: string;
      period: string;
      alertPct: number;
      hardStop: boolean;
    }) => businessService.createBudget(org, body),
    onSuccess: () => void qc.invalidateQueries({ queryKey: keys.scoped(org, "budgets") }),
  });
};

export const useSpendAnalytics = (org: string) =>
  useQuery({ queryKey: keys.scoped(org, "spend"), queryFn: () => businessService.spend(org) });

export const useConsolidatedInvoice = (org: string, year: number, month: number) =>
  useQuery({
    queryKey: [...keys.scoped(org, "invoice"), year, month],
    queryFn: () => businessService.consolidatedInvoice(org, year, month),
  });

export const usePrivatePool = (org: string) =>
  useQuery({ queryKey: keys.scoped(org, "pool"), queryFn: () => businessService.pool(org) });

export const usePoolSearch = (org: string, q: string) =>
  useQuery({
    queryKey: [...keys.scoped(org, "pool-search"), q],
    queryFn: () => businessService.poolSearch(org, q),
  });

export const usePoolChange = (org: string) => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (change: { add: string } | { remove: string }) =>
      "add" in change
        ? businessService.addToPool(org, { providerId: change.add, tags: [] })
        : businessService.removeFromPool(org, change.remove),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["business", org] }),
  });
};
