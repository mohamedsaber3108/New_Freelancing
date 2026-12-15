/** Query + mutation hooks for the shared platform surfaces. */
import { useMutation, useQuery, useQueryClient, type QueryClient } from "@tanstack/react-query";

import { platformService } from "@/services";
import { markAllNotificationsRead, patchNotification } from "./optimistic";
import type {
  AIMemorySettings,
  ChatMessage,
  ConversationThread,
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

/** Send a message. It shows at once (pending), then the server copy replaces it. */
export const useSendMessage = (conversationId: string) =>
  useMutation(sendMessageOptions(useQueryClient(), conversationId));

/** The mutation behind useSendMessage, apart from React so a node test can run it on a QueryClient. */
export function sendMessageOptions(qc: QueryClient, conversationId: string) {
  const key = platformKeys.thread(conversationId);
  return {
    mutationFn: (payload: { body: string; replyTo?: string; attachments?: string[] }) =>
      platformService.postMessage(conversationId, payload),
    onMutate: async (payload: { body: string; replyTo?: string; attachments?: string[] }) => {
      await qc.cancelQueries({ queryKey: key });
      const tempId = `pending-${Date.now()}-${Math.random().toString(16).slice(2)}`;
      qc.setQueryData<ConversationThread>(key, (thread) =>
        thread
          ? {
              ...thread,
              messages: [
                ...thread.messages,
                {
                  id: tempId,
                  author: "",
                  authorRole: "",
                  at: new Date().toISOString(),
                  body: payload.body,
                  mine: true,
                  pending: true,
                  replyTo: payload.replyTo ?? null,
                },
              ],
            }
          : thread,
      );
      return { tempId };
    },
    onSuccess: (message: ChatMessage, _payload: unknown, context: { tempId: string } | undefined) => {
      qc.setQueryData<ConversationThread>(key, (thread) => {
        if (!thread) return thread;
        const rest = thread.messages.filter((m) => m.id !== context?.tempId && m.id !== message.id);
        return {
          ...thread,
          messages: [...rest, { ...message, mine: true }].sort((a, b) => (a.seq ?? 0) - (b.seq ?? 0)),
        };
      });
      void qc.invalidateQueries({ queryKey: platformKeys.conversations });
    },
    onError: (_error: unknown, _payload: unknown, context: { tempId: string } | undefined) => {
      qc.setQueryData<ConversationThread>(key, (thread) =>
        thread ? { ...thread, messages: thread.messages.filter((m) => m.id !== context?.tempId) } : thread,
      );
    },
  };
}

const replaceMessage = (thread: ConversationThread | undefined, message: ChatMessage) =>
  thread
    ? { ...thread, messages: thread.messages.map((m) => (m.id === message.id ? { ...message, mine: true } : m)) }
    : thread;

export const useEditMessage = (conversationId: string) =>
  useMutation(editMessageOptions(useQueryClient(), conversationId));

export function editMessageOptions(qc: QueryClient, conversationId: string) {
  return {
    mutationFn: (payload: { messageId: string; body: string }) =>
      platformService.editMessage(conversationId, payload.messageId, payload.body),
    onSuccess: (message: ChatMessage) =>
      qc.setQueryData<ConversationThread>(platformKeys.thread(conversationId), (t) => replaceMessage(t, message)),
  };
}

export const useDeleteMessage = (conversationId: string) =>
  useMutation(deleteMessageOptions(useQueryClient(), conversationId));

export function deleteMessageOptions(qc: QueryClient, conversationId: string) {
  return {
    mutationFn: (messageId: string) => platformService.deleteMessage(conversationId, messageId),
    onSuccess: (message: ChatMessage) =>
      qc.setQueryData<ConversationThread>(platformKeys.thread(conversationId), (t) => replaceMessage(t, message)),
  };
}

/** Older messages, one page at a time (the thread GET returns the newest page only). */
export const useLoadOlder = (conversationId: string) => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async () => {
      const key = platformKeys.thread(conversationId);
      const current = qc.getQueryData<ConversationThread>(key);
      const before = current?.page?.nextBefore;
      if (!current || before === null || before === undefined) return;
      const older = await platformService.thread(conversationId, { before });
      qc.setQueryData<ConversationThread>(key, (thread) => {
        if (!thread) return thread;
        const known = new Set(thread.messages.map((m) => m.id));
        const fresh = older.messages.filter((m) => !known.has(m.id));
        return { ...thread, messages: [...fresh, ...thread.messages], page: older.page };
      });
    },
  });
};

/* ------------------------------ notifications ------------------------------ */

export const useNotifications = () =>
  useQuery({ queryKey: platformKeys.notifications, queryFn: platformService.notifications });

type NotificationList = Parameters<typeof markAllNotificationsRead>[0];

/** Read or archive shows at once; a failed save puts the old list back, then the list is refetched. */
export const useUpdateNotification = () => {
  const qc = useQueryClient();
  const key = platformKeys.notifications;
  return useMutation({
    mutationFn: platformService.updateNotification,
    onMutate: async (payload) => {
      await qc.cancelQueries({ queryKey: key });
      const previous = qc.getQueryData<NotificationList>(key);
      if (previous) {
        const { id, ...patch } = payload;
        qc.setQueryData<NotificationList>(key, patchNotification(previous, id, patch));
      }
      return { previous };
    },
    onError: (_e, _p, context) => {
      if (context?.previous) qc.setQueryData(key, context.previous);
    },
    onSettled: () => void qc.invalidateQueries({ queryKey: key }),
  });
};

export const useReadAllNotifications = () => {
  const qc = useQueryClient();
  const key = platformKeys.notifications;
  return useMutation({
    mutationFn: platformService.readAllNotifications,
    onMutate: async () => {
      await qc.cancelQueries({ queryKey: key });
      const previous = qc.getQueryData<NotificationList>(key);
      if (previous) qc.setQueryData<NotificationList>(key, markAllNotificationsRead(previous));
      return { previous };
    },
    onError: (_e, _p, context) => {
      if (context?.previous) qc.setQueryData(key, context.previous);
    },
    onSettled: () => void qc.invalidateQueries({ queryKey: key }),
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
