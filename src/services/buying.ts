/** Buying paths and hire steps (Spec 11): estimates, consultations, squads, interviews, rehire. */
import { apiRequest } from "./api-client";

export type EstimateRequest = {
  id: string;
  solutionId: string;
  status: string;
  deadline: string;
  minEstimates: number;
  brief: string;
  invited?: number;
  received?: number;
  price?: { amount: string; currency: string; sampleSize: number; usedEstimates: number; basis: string };
  offeredFirst?: string[];
  message?: string;
};

export type Consultation = {
  reference: string;
  expertName: string;
  consultationType: string;
  durationMinutes: number;
  price: { amount: string; currency: string };
  date: string;
  time: string;
  status: string;
  metering: string;
  paymentRequired: boolean;
  billed: string | null;
  refund: string | null;
  minutesUsed?: number | null;
  minutesSource?: "call" | "typed" | null;
};

export type SquadAssignment = {
  role: string;
  providerId: string;
  name: string;
  cost: string;
  score: number;
};
export type SquadPreview = { assignments: SquadAssignment[]; gaps: string[]; total: string; weeks: number | null };
export type TeamRequestRow = {
  id: string;
  status: string;
  total: string;
  currency: string;
  gaps: string[];
  assignments: SquadAssignment[];
  contractId: string | null;
};
export type SquadInvoice = {
  reference: string;
  currency: string;
  total: string;
  lines: { role: string; name: string; amount: string }[];
  note: string;
};

export type Interview = {
  id: string;
  status: "proposed" | "confirmed" | "declined" | "cancelled";
  myRole: "client" | "provider";
  providerId: string;
  providerName: string;
  clientName: string;
  slots: { start: string; end: string }[];
  chosenStart: string | null;
  chosenEnd: string | null;
  link: string;
  note: string;
  /** Set when the server opened a call room for this interview (calls on, interview confirmed). */
  callRoomId?: string | null;
};

const post = <T>(path: string, body?: unknown) => apiRequest<T>(path, { method: "POST", body });

export const buyingService = {
  openEstimate: (solutionId: string, brief: string, deadlineHours: number) =>
    post<EstimateRequest>(`/buying/solutions/${solutionId}/estimate-requests`, { brief, deadlineHours }),
  estimate: (id: string) => apiRequest<EstimateRequest>(`/buying/estimate-requests/${id}`),
  invited: () => apiRequest<{ results: EstimateRequest[] }>("/buying/estimate-requests/invited"),
  sendEstimate: (id: string, amount: string, days: number, notes: string) =>
    post<{ id: string }>(`/buying/estimate-requests/${id}/estimates`, { amount, days, notes }),

  consultations: () =>
    apiRequest<{ asClient: Consultation[]; asExpert: Consultation[]; experts: { id: string; name: string }[] }>(
      "/consultations/mine",
    ),
  cancelConsultation: (reference: string) => post<Consultation>(`/consultations/${reference}/cancel`),
  payConsultation: (reference: string) => post<Consultation>(`/consultations/${reference}/pay`),
  completeConsultation: (reference: string, actualMinutes: number | undefined, notes: string[]) =>
    post<Consultation>(`/consultations/${reference}/complete`, { actualMinutes, notes }),
  publishSlot: (expertId: string, start: string, end: string) =>
    post<{ id: string }>("/consultations/slots", { expertId, start, end }),

  previewSquad: (solutionId: string, budget: string, currency: string) =>
    post<SquadPreview>("/buying/squads/propose", { solutionId, budget, currency }),
  saveSquad: (solutionId: string, budget: string, currency: string) =>
    post<{ id: string }>("/buying/team-requests", { solutionId, budget, currency }),
  squads: () => apiRequest<{ results: TeamRequestRow[] }>("/buying/team-requests"),
  squadContract: (id: string) =>
    post<{ contractId: string; reference: string; total: string }>(`/buying/team-requests/${id}/contract`),
  squadInvoice: (id: string) => apiRequest<SquadInvoice>(`/buying/team-requests/${id}/invoice`),

  interviews: () => apiRequest<{ results: Interview[] }>("/interviews"),
  offerInterview: (b: { providerId: string; slots: { start: string; end: string }[]; link: string; note: string }) =>
    post<Interview>("/interviews", b),
  confirmInterview: (id: string, slotIndex: number) => post<Interview>(`/interviews/${id}/confirm`, { slotIndex }),
  declineInterview: (id: string) => post<Interview>(`/interviews/${id}/decline`),
  cancelInterview: (id: string) => post<Interview>(`/interviews/${id}/cancel`),
  interviewLink: (id: string, link: string) => post<Interview>(`/interviews/${id}/link`, { link }),

  rehire: (contractId: string) => post<{ id: string }>(`/contracts/${contractId}/rehire`),
  retainer: (contractId: string, weeklyHours: number) =>
    post<{ id: string }>(`/contracts/${contractId}/retainer`, { weeklyHours }),
};
