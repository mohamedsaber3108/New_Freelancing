/** Query + mutation hooks for the recruiter shortlist (Spec 04). */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { recruiterService } from "@/services/recruiter";

export const recruiterKeys = {
  requests: ["recruiter", "requests"] as const,
  invites: ["recruiter", "invites"] as const,
};

/** Refetch every minute while a shortlist is still being collected. */
export const useShortlistRequests = () =>
  useQuery({
    queryKey: recruiterKeys.requests,
    queryFn: recruiterService.requests,
    refetchInterval: (query) =>
      query.state.data?.results.some((r) => r.status !== "published") ? 60_000 : false,
  });

export const useProviderInvites = () =>
  useQuery({ queryKey: recruiterKeys.invites, queryFn: recruiterService.invites });

export const useRespondToInvite = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: recruiterService.respond,
    onSuccess: () => void qc.invalidateQueries({ queryKey: recruiterKeys.invites }),
  });
};
