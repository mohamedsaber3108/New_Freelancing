/** Query + mutation hooks for the shared platform surfaces. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { platformService } from "@/services";
import type {
  AIMemorySettings,
  NotificationPreferences,
  PrivacySettings,
  ProfileSettings,
} from "@/types/platform";

export const platformKeys = {
  conversations: ["platform", "conversations"] as const,
  thread: (id: string) => ["platform", "thread", id] as const,
  notifications: ["platform", "notifications"] as const,
  notificationPrefs: ["platform", "notification-prefs"] as const,
  calendar: ["platform", "calendar"] as const,
  documents: ["platform", "documents"] as const,
  dataRoom: ["platform", "data-room"] as const,
  finance: ["platform", "finance"] as const,
  financeRows: (kind: string) => ["platform", "finance", kind] as const,
  contracts: ["platform", "contracts"] as const,
  contract: (id: string) => ["platform", "contract", id] as const,
  trust: ["platform", "trust"] as const,
  reviews: ["platform", "reviews"] as const,
  support: ["platform", "support"] as const,
  profile: ["platform", "profile-settings"] as const,
  privacy: ["platform", "privacy"] as const,
  memory: ["platform", "ai-memory"] as const,
  status: ["platform", "system-status"] as const,
};


/* -------------------------------- messaging -------------------------------- */

export const useConversations = () =>
  useQuery({ queryKey: platformKeys.conversations, queryFn: platformService.conversations });

export const useThread = (id: string) =>
  useQuery({
    queryKey: platformKeys.thread(id),
    queryFn: () => platformService.thread(id),
    enabled: Boolean(id),
  });

/* ------------------------------ notifications ------------------------------ */

export const useNotifications = () =>
  useQuery({ queryKey: platformKeys.notifications, queryFn: platformService.notifications });

export const useUpdateNotification = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: platformService.updateNotification,
    onSuccess: () => void qc.invalidateQueries({ queryKey: platformKeys.notifications }),
  });
};

export const useReadAllNotifications = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: platformService.readAllNotifications,
    onSuccess: () => void qc.invalidateQueries({ queryKey: platformKeys.notifications }),
  });
};

export const useNotificationPreferences = () =>
  useQuery({
    queryKey: platformKeys.notificationPrefs,
    queryFn: platformService.notificationPreferences,
  });

export const useSaveNotificationPreferences = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: Partial<NotificationPreferences>) =>
      platformService.saveNotificationPreferences(payload),
    onSuccess: (data) => qc.setQueryData(platformKeys.notificationPrefs, data),
  });
};

/* ------------------------- calendar, docs, data room ------------------------ */

export const useCalendar = () =>
  useQuery({ queryKey: platformKeys.calendar, queryFn: platformService.calendar });

export const useDocuments = () =>
  useQuery({ queryKey: platformKeys.documents, queryFn: platformService.documents });

export const useDataRoom = () =>
  useQuery({ queryKey: platformKeys.dataRoom, queryFn: platformService.dataRoom });

/* --------------------------- finance and contracts -------------------------- */

export const useFinanceOverview = () =>
  useQuery({ queryKey: platformKeys.finance, queryFn: platformService.finance });

export const useFinanceRows = (
  kind: "invoices" | "payments" | "payouts" | "refunds" | "credits" | "history",
) =>
  useQuery({
    queryKey: platformKeys.financeRows(kind),
    queryFn: () => platformService.financeRows(kind),
  });

export const useContracts = () =>
  useQuery({ queryKey: platformKeys.contracts, queryFn: platformService.contracts });

export const useContract = (id: string) =>
  useQuery({
    queryKey: platformKeys.contract(id),
    queryFn: () => platformService.contract(id),
    enabled: Boolean(id),
  });

/* ---------------------------- trust and reviews ----------------------------- */

export const useTrustProfile = () =>
  useQuery({ queryKey: platformKeys.trust, queryFn: platformService.trust });

export const useReviewSubjects = () =>
  useQuery({ queryKey: platformKeys.reviews, queryFn: platformService.reviewSubjects });

export const useSubmitReview = () =>
  useMutation({ mutationFn: (payload: Record<string, unknown>) => platformService.submitReview(payload) });

/* ---------------------------------- support --------------------------------- */

export const useSupport = () =>
  useQuery({ queryKey: platformKeys.support, queryFn: platformService.support });

export const useOpenTicket = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: platformService.openTicket,
    onSuccess: () => void qc.invalidateQueries({ queryKey: platformKeys.support }),
  });
};

/* --------------------------------- settings --------------------------------- */

export const useProfileSettings = () =>
  useQuery({ queryKey: platformKeys.profile, queryFn: platformService.profileSettings });

export const useSaveProfileSettings = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: Partial<ProfileSettings>) => platformService.saveProfileSettings(payload),
    onSuccess: (data) => qc.setQueryData(platformKeys.profile, data),
  });
};

export const usePrivacySettings = () =>
  useQuery({ queryKey: platformKeys.privacy, queryFn: platformService.privacy });

export const useSavePrivacySettings = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: Partial<PrivacySettings>) => platformService.savePrivacy(payload),
    onSuccess: (data) => qc.setQueryData(platformKeys.privacy, data),
  });
};

export const useAIMemory = () =>
  useQuery({ queryKey: platformKeys.memory, queryFn: platformService.aiMemory });

export const useSaveAIMemory = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: Partial<AIMemorySettings>) => platformService.saveAIMemory(payload),
    onSuccess: (data) => qc.setQueryData(platformKeys.memory, data),
  });
};

export const useForgetMemory = () => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: platformService.forgetMemory,
    onSuccess: (data) => qc.setQueryData(platformKeys.memory, data),
  });
};

/* ---------------------------------- status ---------------------------------- */

export const useSystemStatus = () =>
  useQuery({ queryKey: platformKeys.status, queryFn: platformService.systemStatus });
