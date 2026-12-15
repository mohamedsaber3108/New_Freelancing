/**
 * Recruiter shortlist service calls (Spec 04). Map 1:1 to apps.search endpoints.
 * `status` and the suggestion codes are server codes; the UI translates them.
 */
import { apiList, apiRequest } from "./api-client";

export type ShortlistStatus = "searching" | "collecting" | "published";
export type WidenSuggestion = "raise_budget" | "fewer_required_skills" | "extend_deadline";

export type ShortlistEntry = {
  providerId: string;
  name: string;
  score: number;
  why: string;
  note: string;
  earliestStart: string | null;
};

export type ShortlistRequest = {
  id: string;
  status: ShortlistStatus;
  slaDeadline: string | null;
  publishedAt: string | null;
  invited: number;
  confirmed: number;
  shortlist: ShortlistEntry[];
  widenSuggestions: WidenSuggestion[];
};

export type ProviderInvite = {
  requestId: string;
  providerId: string;
  providerName: string;
  status: "invited" | "interested" | "declined" | "expired";
  requestStatus: ShortlistStatus | "done";
  slaDeadline: string | null;
  skills: string[];
  industry: string;
  timeline: string;
  invitedAt: string;
};

export const recruiterService = {
  requests: () => apiList<ShortlistRequest>("/discovery/match-requests"),
  invites: () => apiList<ProviderInvite>("/discovery/match-invites"),
  respond: (payload: { requestId: string; interested: boolean; note?: string }) =>
    apiRequest<{ requestId: string; status: ProviderInvite["status"] }>(
      `/discovery/match-requests/${payload.requestId}/respond`,
      { method: "POST", body: { interested: payload.interested, note: payload.note ?? "" } },
    ),
};
