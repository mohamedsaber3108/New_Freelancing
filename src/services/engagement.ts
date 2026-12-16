/**
 * Proposals, contracts, milestone delivery, workspace, timesheets and continuity (Spec 08).
 * One function per backend endpoint in apps/engagement. Money amounts are strings from the server.
 */
import type { CheckoutSummary } from "@/types/engagement";

import { apiList, apiRequest } from "./api-client";

export type ProposalStatus =
  | "draft"
  | "sent"
  | "shortlisted"
  | "accepted"
  | "rejected"
  | "not_selected"
  | "expired"
  | "withdrawn";

export type ClientProposal = {
  id: string;
  requestId: string;
  requestTitle: string;
  freelancerName: string;
  coverLetter: string;
  price: string | null;
  currency: string;
  timeline: string;
  status: ProposalStatus;
  sentAt: string | null;
  expiresAt: string | null;
  decisionReason: string;
};

export type ContractStatus =
  | "draft"
  | "pending_signatures"
  | "active"
  | "completed"
  | "terminated"
  | "superseded";

export type Clause = {
  code: string;
  title_en: string;
  title_ar: string;
  body_en: string;
  body_ar: string;
  legal_review_required: boolean;
};

export type LegalContract = {
  id: string;
  reference: string;
  title: string;
  version: number;
  status: ContractStatus;
  billingMode: "fixed" | "hourly";
  currency: string;
  value: string;
  hourlyRate: string | null;
  weeklyCapMinutes: number | null;
  ipTransfer: string;
  revisionsIncluded: number;
  clauses: Clause[];
  legalReviewRequired: boolean;
  sha256: string;
  signatures: { role: "client" | "provider"; signedAt: string; sha256: string }[];
  myRole: "client" | "provider" | null;
  parentId: string | null;
  financeContractId: string | null;
  pdf: null;
  /** The project of this contract was accepted: the client may rehire or start a retainer. */
  completedProject?: boolean;
};

export type ContractDiff = {
  from: number;
  to: number;
  value: { before: string; after: string };
  clauses: { code: string; before: Clause | null; after: Clause | null }[];
};

export type QaResult = {
  status: "passed" | "failed";
  score: number;
  blocking: false;
  checks: { rule: string; status: "passed" | "failed"; detail: string }[];
};

export type Submission = {
  id: string;
  number: number;
  files: { id: string; name: string }[];
  links: string[];
  notes: string;
  checklist: { text: string; done: boolean }[];
  qa: QaResult;
  reviewComments: string;
  submittedAt: string;
};

export type MilestoneState = {
  id: string;
  state: string;
  revisionsUsed: number;
  revisionsIncluded: number;
  autoReleaseAt: string | null;
  submission: Submission | null;
  results?: Submission[];
};

export type Task = {
  id: string;
  title: string;
  columnId: string;
  assignee: "" | "client" | "provider";
  priority: string;
  due: string | null;
  position: number;
  milestoneId: string | null;
};
export type Board = { columns: { id: string; name: string; cards: Task[] }[] };

export type ActivityRow = {
  id: string;
  at: string;
  action: string;
  kind: string;
  actor: "client" | "provider" | "system";
  textEn: string;
  textAr: string;
};

export type Risk = {
  id: string;
  code: string;
  title: string;
  severity: string;
  impact: string;
  source: string;
};

export type Digest = {
  headline: string;
  done: string[];
  in_progress: string[];
  needs_your_action: string[];
  risks: string[];
  events: number;
  period: { from: string; to: string };
};

export type Timesheet = {
  id: string;
  weekStart: string;
  status: "open" | "submitted" | "approved" | "disputed";
  totalMinutes: number;
  amount: string;
  billingStatus: string;
  autoApproveAt: string | null;
  entries: { id: string; date: string; minutes: number; description: string }[];
};

export type Workspace = {
  id: string;
  name: string;
  role: "client" | "provider";
  progress: number;
  summary: string;
  contractRef: { id: string; status: ContractStatus; billingMode: string; version: number } | null;
  milestones: {
    id: string;
    name: string;
    state?: string;
    amount?: number | string;
    due?: string;
    revisionsUsed: number;
    revisionsIncluded: number;
  }[];
  handoverId: string | null;
  money: { currency: string; budget: string; paid: string };
  finance: { milestones: { label: string; amount: string; status: string }[] };
  files: { name?: string }[];
  meetings: { title?: string; at?: string }[];
};

export type HandoverPack = {
  id: string;
  projectId: string;
  createdAt: string;
  approvedAt: string | null;
  toProviderId: string | null;
  matchRequestId: string | null;
  content?: {
    scope: string[];
    acceptedMilestones: { name: string; amount: string; currency: string }[];
    openMilestones: { name: string; state: string }[];
    openTasks: { title: string; column: string }[];
    decisions: { title: string; status: string }[];
    files: { name: string }[];
  };
};

export type OfferInput = {
  title: string;
  scope: string;
  milestones: { name: string; amount: string; days: number }[];
  currency: string;
  delivery_days: number;
  revisions: number;
};

const post = <T>(path: string, body?: unknown) => apiRequest<T>(path, { method: "POST", body });

export const engagementService = {
  // proposals (client)
  proposals: () => apiList<ClientProposal>("/org/proposals"),
  shortlist: (id: string) => post<{ status: ProposalStatus }>(`/org/proposals/${id}/shortlist`),
  decline: (id: string, reason: string) =>
    post<{ status: ProposalStatus }>(`/org/proposals/${id}/decline`, { reason }),
  accept: (id: string) =>
    post<{ status: ProposalStatus; contract: LegalContract }>(`/org/proposals/${id}/accept`),
  // offers
  sendOffer: (conversationId: string, offer: OfferInput) =>
    post<unknown>(`/offers/conversations/${conversationId}`, offer),
  acceptOffer: (messageId: string) =>
    post<{ contract: LegalContract; next: "sign" }>(`/offers/${messageId}/accept`),
  declineOffer: (messageId: string) => post<{ status: string }>(`/offers/${messageId}/decline`),
  // contracts
  contract: (id: string) => apiRequest<LegalContract>(`/contracts/${id}`),
  sendForSignature: (id: string) => post<LegalContract>(`/contracts/${id}/send`),
  sign: (id: string) => post<LegalContract>(`/contracts/${id}/sign`),
  diff: (id: string) => apiRequest<ContractDiff>(`/contracts/${id}/diff`),
  fund: (id: string) =>
    post<{ contractId: string; checkout: CheckoutSummary }>(`/contracts/${id}/fund`),
  documentPath: (id: string, lang: "en" | "ar") => `/api/v1/contracts/${id}/document?lang=${lang}`,
  // milestones
  milestone: (id: string) => apiRequest<MilestoneState>(`/engagement/milestones/${id}`),
  submitMilestone: (
    id: string,
    body: {
      files: string[];
      links: string[];
      notes: string;
      checklist: { text: string; done: boolean }[];
    },
  ) => post<MilestoneState>(`/engagement/milestones/${id}/submit`, body),
  acceptMilestone: (id: string) =>
    post<{ accepted: boolean }>("/engagement/milestone-accept", { milestoneId: id }),
  /** The client frees a warranty hold early (Spec 06 req 3.5). `released` is false when nothing is held. */
  releaseWarranty: (id: string) =>
    apiRequest<{ released: boolean }>("/finance/milestones/release-warranty", {
      method: "POST",
      body: { milestoneId: id },
    }),
  requestChanges: (id: string, comments: string) =>
    post<MilestoneState>(`/engagement/milestones/${id}/changes`, { comments }),
  /** Goes to the Spec 09 dispute function on the server (negotiation deadline, Dispute Desk). */
  disputeMilestone: (id: string, reason: string, reasonCode = "other") =>
    post<{ disputeId: string }>(`/engagement/milestones/${id}/dispute`, { reason, reasonCode }),
  // workspace
  workspace: (id: string) => apiRequest<Workspace>(`/projects/${id}/workspace`),
  activity: (id: string) => apiRequest<{ results: ActivityRow[] }>(`/projects/${id}/activity`),
  board: (id: string) => apiRequest<Board>(`/projects/${id}/tasks`),
  addTask: (id: string, body: { title: string; columnId?: string }) =>
    post<Task>(`/projects/${id}/tasks`, body),
  patchTask: (
    id: string,
    taskId: string,
    body: Partial<{ columnId: string; position: number; assignee: string; milestoneId: string | null }>,
  ) => apiRequest<Task>(`/projects/${id}/tasks/${taskId}`, { method: "PATCH", body }),
  deleteTask: (id: string, taskId: string) =>
    apiRequest<void>(`/projects/${id}/tasks/${taskId}`, { method: "DELETE" }),
  risks: (id: string) => apiRequest<{ results: Risk[] }>(`/projects/${id}/risks`),
  digest: (id: string, days: 1 | 7) =>
    apiRequest<Digest>(`/projects/${id}/digest`, { query: { days } }),
  // timesheets
  timesheets: (contractId: string) =>
    apiRequest<{ results: Timesheet[] }>(`/contracts/${contractId}/timesheets`),
  logTime: (contractId: string, body: { date: string; minutes: number; description: string }) =>
    post<unknown>(`/contracts/${contractId}/timesheets`, body),
  sheetAction: (
    contractId: string,
    action: "submit" | "approve" | "dispute",
    body: { week: string; reason?: string | undefined },
  ) => post<Timesheet>(`/contracts/${contractId}/timesheets/${action}`, body),
  // continuity
  endContract: (projectId: string, reason: string) =>
    post<{ handover: HandoverPack }>(`/projects/${projectId}/end-contract`, { reason }),
  handover: (id: string) => apiRequest<HandoverPack>(`/handover/${id}`),
  invite: (id: string, providerId: string) =>
    post<HandoverPack>(`/handover/${id}/invite`, { providerId }),
  approveHandover: (id: string) => post<HandoverPack>(`/handover/${id}/approve`),
};
