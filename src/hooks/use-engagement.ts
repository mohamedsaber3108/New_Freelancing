/** Query and mutation hooks for proposals, contracts and the project workspace (Spec 08). */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { engagementService as s, type Board } from "@/services/engagement";

import { moveTaskInBoard } from "./optimistic";

const ROOT = ["engagement"] as const;

/** Every write refreshes every Spec 08 query: the screens are small and show linked data. */
export function useEngagementMutation<A, R>(fn: (arg: A) => Promise<R>) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => void qc.invalidateQueries({ queryKey: ROOT }),
  });
}

export const useClientProposals = () =>
  useQuery({ queryKey: [...ROOT, "proposals"], queryFn: s.proposals });

export const useLegalContract = (id: string) =>
  useQuery({ queryKey: [...ROOT, "contract", id], queryFn: () => s.contract(id), retry: false });

export const useContractDiff = (id: string, enabled: boolean) =>
  useQuery({
    queryKey: [...ROOT, "diff", id],
    queryFn: () => s.diff(id),
    enabled,
    retry: false,
  });

export const useWorkspace = (id: string) =>
  useQuery({ queryKey: [...ROOT, "workspace", id], queryFn: () => s.workspace(id), retry: false });

export const useProjectActivity = (id: string) =>
  useQuery({ queryKey: [...ROOT, "activity", id], queryFn: () => s.activity(id) });

export const useBoard = (id: string) =>
  useQuery({ queryKey: [...ROOT, "board", id], queryFn: () => s.board(id) });

export const useRisks = (id: string) =>
  useQuery({ queryKey: [...ROOT, "risks", id], queryFn: () => s.risks(id) });

export const useDigest = (id: string, days: 1 | 7) =>
  useQuery({ queryKey: [...ROOT, "digest", id, days], queryFn: () => s.digest(id, days) });

export const useTimesheets = (contractId: string | undefined) =>
  useQuery({
    queryKey: [...ROOT, "timesheets", contractId],
    queryFn: () => s.timesheets(contractId ?? ""),
    enabled: Boolean(contractId),
  });

export const useMilestoneDetail = (id: string, enabled: boolean) =>
  useQuery({ queryKey: [...ROOT, "milestone", id], queryFn: () => s.milestone(id), enabled });

export const useHandover = (id: string | undefined) =>
  useQuery({
    queryKey: [...ROOT, "handover", id],
    queryFn: () => s.handover(id ?? ""),
    enabled: Boolean(id),
    retry: false,
  });

/** Move a card: the board changes at once, rolls back if the save fails, and refetches when done. */
export function usePatchTask(projectId: string) {
  const qc = useQueryClient();
  const key = [...ROOT, "board", projectId];
  return useMutation({
    mutationFn: (a: { id: string; body: Parameters<typeof s.patchTask>[2] }) =>
      s.patchTask(projectId, a.id, a.body),
    onMutate: async (a) => {
      await qc.cancelQueries({ queryKey: key });
      const previous = qc.getQueryData<Board>(key);
      const { columnId, position } = a.body;
      if (previous && columnId !== undefined && position !== undefined) {
        qc.setQueryData<Board>(key, moveTaskInBoard(previous, a.id, columnId, position));
      }
      return { previous };
    },
    onError: (_e, _a, context) => {
      if (context?.previous) qc.setQueryData(key, context.previous);
    },
    onSettled: () => void qc.invalidateQueries({ queryKey: ROOT }),
  });
}
