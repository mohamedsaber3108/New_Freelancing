/** Video calls (Spec 07 task 11): the apps/realtime calls API. Off unless the server enables it. */
import { apiRequest } from "./api-client";

export type CallState = {
  id: string;
  status: string;
  recording: string;
  consent: { agreed: number; of: number };
  billableMinutes: number;
  recapStatus: string;
  recap: unknown;
};

export const callsService = {
  open: (target: { conversationId: string } | { projectId: string } | { interviewId: string }) =>
    apiRequest<CallState>("/calls/rooms", { method: "POST", body: target }),
  token: (roomId: string) =>
    apiRequest<{ token: string; url: string }>(`/calls/rooms/${roomId}/token`, { method: "POST" }),
  consent: (roomId: string, recording: boolean) =>
    apiRequest<CallState>(`/calls/rooms/${roomId}/consent`, { method: "POST", body: { recording } }),
  end: (roomId: string) => apiRequest<CallState>(`/calls/rooms/${roomId}/end`, { method: "POST" }),
};
