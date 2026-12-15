/**
 * Trust APIs (Spec 09): double-blind reviews, DSS formula, verification status, skill tests and
 * disputes for the parties. Staff Dispute Desk calls are in `staffTrustService` below.
 * Money actions (accepting a split, a staff decision) need a fresh step-up; the HTTP transport
 * asks for the password and retries.
 */
import type { Paginated } from "@/types";

import { apiList, apiRequest } from "./api-client";

export type ReviewCriteriaKey = "quality" | "communication" | "timeliness" | "value" | "would_rehire";

export type ReviewShape = {
  id: string;
  side: "client" | "provider";
  rating: number;
  criteria: Record<ReviewCriteriaKey, number>;
  body: string;
  status: "submitted" | "held" | "rejected";
  visible: boolean;
  response: string | null;
  privateFeedback?: string;
};

export type ReviewStatus = {
  side: "client" | "provider";
  canReview: boolean;
  mine: ReviewShape | null;
  theirs: ReviewShape | null;
  theirsSubmitted: boolean;
  revealAt: string | null;
};

export type DssFormula = {
  version: string;
  formula: string;
  weights: Record<string, string>;
  k: number;
  minContracts: number;
  windowMonths: number;
  defaultPlatformMean: string;
  levels: {
    level: string;
    minContracts: number;
    minDss?: string;
    minEarnings?: string;
    noRecentViolation?: boolean;
  }[];
};

export type VerificationStatusRow = {
  tier: string;
  status: string;
  reason: string;
  decidedAt: string | null;
};

export type SkillTestRow = {
  id: string;
  skill: string;
  title: string;
  titleAr: string;
  durationMin: number;
  passMark: number;
  questionCount: number;
  isExample: boolean;
};

export type AttemptQuestion = {
  id: string;
  type: "mcq" | "short";
  body: string;
  bodyAr: string;
  options: { id: string; text: string; textAr: string }[];
  multiple: boolean;
  answer: string | string[] | null;
};

export type AttemptView = {
  id: string;
  test: { id: string; title: string; titleAr: string };
  status: "in_progress" | "passed" | "failed" | "expired";
  startedAt: string;
  expiresAt: string;
  serverNow: string;
  questions: AttemptQuestion[];
};

export type AttemptResult = {
  id: string;
  status: AttemptView["status"];
  score: number | null;
  passMark: number;
  submittedAt: string | null;
  test?: string;
  skill?: string;
};

export type DisputeStage = "negotiation" | "mediation" | "decision" | "closed";

export type PartyDispute = {
  id: string;
  side: "client" | "provider" | null;
  status: string;
  stage: DisputeStage;
  reasonCode: string;
  reason: string;
  milestone: { id: string; name: string; amount: string; currency: string } | null;
  stageDueAt: string | null;
  resolution: string;
  timeline: { id: string; title: string; at: string; detail: string; by?: string }[];
  evidence: { id: string; side: string; kind: string; text: string; at: string }[];
  proposals: {
    id: string;
    mine: boolean;
    amountToClient: string;
    amountToProvider: string;
    note: string;
    status: string;
  }[];
};

export type DisputableMilestone = {
  id: string;
  name: string;
  project: string;
  amount: string;
  currency: string;
};

export const DISPUTE_REASONS = [
  "not_delivered",
  "quality",
  "scope",
  "late",
  "unresponsive",
  "other",
] as const;

export const trustService = {
  reviewStatus: (projectId: string) =>
    apiRequest<ReviewStatus>("/platform/review-status", { query: { projectId } }),
  respondToReview: (reviewId: string, text: string) =>
    apiRequest<{ id: string; response: string }>("/platform/review-respond", {
      method: "POST",
      body: { reviewId, text },
    }),
  dssFormula: () => apiRequest<DssFormula>("/trust/help/dss"),
  verificationStatus: () => apiList<VerificationStatusRow>("/trust/verification-status"),
  skillTests: () => apiList<SkillTestRow>("/trust/skill-tests"),
  myAttempts: () => apiList<AttemptResult>("/trust/attempts"),
  startTest: (id: string) =>
    apiRequest<AttemptView>(`/trust/skill-tests/${id}/start`, { method: "POST" }),
  saveAnswers: (id: string, answers: Record<string, string | string[]>) =>
    apiRequest<{ saved: number }>(`/trust/attempts/${id}/answers`, {
      method: "POST",
      body: { answers },
    }),
  submitAttempt: (id: string, answers: Record<string, string | string[]>) =>
    apiRequest<AttemptResult>(`/trust/attempts/${id}/submit`, {
      method: "POST",
      body: { answers },
    }),
  disputes: () => apiList<PartyDispute>("/trust/disputes"),
  disputable: () => apiList<DisputableMilestone>("/trust/disputes/eligible"),
  dispute: (id: string) => apiRequest<PartyDispute>(`/trust/disputes/${id}`),
  openDispute: (body: { milestoneId: string; reasonCode: string; reason: string }) =>
    apiRequest<PartyDispute>("/trust/disputes/open", { method: "POST", body }),
  addEvidence: (id: string, text: string) =>
    apiRequest<{ id: string }>(`/trust/disputes/${id}/evidence`, {
      method: "POST",
      body: { kind: "text", text },
    }),
  proposeSplit: (id: string, amountToClient: string, note: string) =>
    apiRequest<{ id: string; status: string }>(`/trust/disputes/${id}/proposals`, {
      method: "POST",
      body: { amountToClient, note },
    }),
  respondToSplit: (proposalId: string, accept: boolean) =>
    apiRequest<{ id: string; status: string }>(`/trust/dispute-proposals/${proposalId}/respond`, {
      method: "POST",
      body: { accept },
    }),
};

// ── staff: Dispute Desk ────────────────────────────────────────────────────────
export type StaffSla = {
  state: "on_track" | "due_soon" | "overdue" | "closed" | "none";
  hoursLeft: number | null;
};

export type StaffDisputeRow = {
  uuid: string;
  project: string | null;
  project_label: string;
  opened_by: string | null;
  status: string;
  amount: string;
  milestone: string | null;
  reason_code: string;
  stage_due_at: string | null;
  sla: StaffSla;
  created_at: string;
  updated_at: string;
};

export type StaffDisputeDetail = StaffDisputeRow & {
  reason: string;
  timeline: { id: string; title: string; at: string; detail: string; by?: string }[];
  resolution: string;
  evidence_items: { uuid: string; side: string; kind: string; text: string; created_at: string }[];
  proposals: {
    uuid: string;
    amount_to_client: string;
    amount_to_provider: string;
    status: string;
    note: string;
  }[];
  decisions: {
    uuid: string;
    source: string;
    refund_amount: string;
    status: string;
    rationale: string;
    decided_by: string | null;
    approved_by: string | null;
  }[];
};

export type DisputeSummary = {
  timeline: { date: string; event: string; evidence_ids: string[] }[];
  client_position: { claims: string[]; supported: string[]; unsupported: string[] };
  provider_position: { claims: string[]; supported: string[]; unsupported: string[] };
  criteria_check: { criterion: string; status: string; evidence_ids: string[] }[];
  open_questions: string[];
};

export type DisputeSummaryRun = {
  engine: string;
  baseline: DisputeSummary;
  ai: { status: string; runId: string | null };
};

export const staffTrustService = {
  disputes: (query: { page?: number; page_size?: number; status?: string }) =>
    apiList<StaffDisputeRow>("/staff/disputes", { query }) as Promise<Paginated<StaffDisputeRow>>,
  dispute: (uuid: string) => apiRequest<StaffDisputeDetail>(`/staff/disputes/${uuid}`),
  startMediation: (uuid: string) =>
    apiRequest<{ uuid: string; status: string }>(`/staff/disputes/${uuid}/mediation`, {
      method: "POST",
    }),
  proposeDecision: (uuid: string, refundAmount: string, rationale: string) =>
    apiRequest<{ decision: string; status: string; dispute: string }>(
      `/staff/disputes/${uuid}/decision`,
      { method: "POST", body: { refundAmount, rationale } },
    ),
  approveDecision: (uuid: string, approve: boolean, reason: string) =>
    apiRequest<{ decision: string; status: string }>(`/staff/disputes/${uuid}/approval`, {
      method: "POST",
      body: { approve, reason },
    }),
  summary: (disputeId: string) =>
    apiRequest<DisputeSummaryRun>("/staff/ai/dispute-summary", {
      method: "POST",
      body: { disputeId },
    }),
};
