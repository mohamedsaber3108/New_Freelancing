/**
 * Problem-to-engagement journey: AI discovery, extraction, routing, solution
 * design, matching, interviews, proposals, quotes, negotiation, contract and
 * checkout. Frontend-only shapes; mirrored 1:1 by the future REST resources.
 */

export type IntakeChannel = "text" | "voice" | "file" | "image" | "brief" | "url";

export type IntakeAttachment = {
  id: string;
  channel: IntakeChannel;
  label: string;
  detail: string;
};

export type DiscoveryTurn = {
  id: string;
  role: "user" | "assistant";
  content: string;
  at: string;
  /** Assistant turns may propose quick answers. */
  suggestions?: string[];
};

export type BriefPriority = "speed" | "cost" | "quality" | "risk";

export type ExtractedBrief = {
  goal: string;
  scope: string;
  industry: string;
  skills: string[];
  timeline: string;
  budgetMin: number;
  budgetMax: number;
  currency: string;
  /** False when the client named no currency; the UI shows "currency not stated". */
  currencyKnown?: boolean;
  /** False when the client has not stated a budget; UI must not show "0 – 0". */
  budgetKnown?: boolean;
  /** Fields extraction could not find (e.g. "skills", "budget", "timeline"). */
  missing?: string[];
  constraints: string[];
  dependencies: string[];
  expectedOutcome: string;
  priority: BriefPriority;
  /** 0–100 model confidence, used to nudge the confirmation step. */
  confidence: number;
  clarifications: string[];
  /** Set only by a model-refined brief (Spec 05): what the model assumed and could not tell. */
  aiAssumptions?: string[];
  aiUnknowns?: string[];
};

export type RoutePathId =
  | "consultation"
  | "service"
  | "talent"
  | "team"
  | "agency"
  | "managed_outcome"
  | "continuation";

export type PriceBand = {
  low: number;
  median: number;
  high: number;
  currency: string;
  sampleSize: number;
  basis: string;
  weeks: [number, number] | null;
};

/** Anonymous intake session (Spec 11): claimed by the account that registers next. */
export type IntakeSession = { id: string; claimKey: string; expiresAt: string };

export type RoutingOption = {
  id: RoutePathId;
  title: string;
  summary: string;
  fit: number;
  /** Level shown to users instead of a percent: the number is a ranking aid, not a match. */
  estimatedConfidence?: "low" | "medium" | "high";
  why: string[];
  tradeoffs: string[];
  /** Real catalog data only (25th-75th percentile) or null when too few rows exist. */
  estimatedCost: [number, number] | null;
  estimatedWeeks: [number, number] | null;
  priceBand?: PriceBand | null;
  bestWhen: string;
  recommended: boolean;
};

export type BlueprintMilestone = {
  id: string;
  name: string;
  weeks: number;
  deliverables: string[];
  payoutPct: number;
  acceptance: string;
};

export type SolutionBlueprint = {
  id: string;
  title: string;
  summary: string;
  scope: string[];
  outOfScope: string[];
  deliverables: string[];
  roles: { role: string; allocation: string; seniority: string }[];
  teamSize: number;
  milestones: BlueprintMilestone[];
  weeks: number;
  budget: { low: number; high: number; currency: string };
  risks: { risk: string; severity: "low" | "medium" | "high"; mitigation: string }[];
  dependencies: string[];
  acceptanceCriteria: string[];
};

export type MatchCandidate = {
  id: string;
  discoveryId: string;
  name: string;
  kind: "talent" | "service" | "solution" | "team" | "expert";
  headline: string;
  initials: string;
  score: number;
  why: string[];
  evidence: { label: string; detail: string }[];
  relevantProjects: { title: string; outcome: string; year: number }[];
  outcomeHistory: { onTimePct: number; acceptanceRate: number; rehireRate: number; delivered: number };
  availability: string;
  startWithinDays: number;
  budgetFit: "under" | "within" | "above";
  indicativePrice: number;
  currency: string;
  risk: { level: "low" | "medium" | "high"; note: string };
  rating: number;
  reviewCount: number;
};

export type InterviewQuestion = {
  id: string;
  question: string;
  intent: string;
  signal: string;
};

export type InterviewKit = {
  candidateId: string;
  candidateName: string;
  questions: InterviewQuestion[];
  scorecard: { id: string; criterion: string; weight: number }[];
  suggestedEvidence: string[];
};

export type InterviewDecision = "advance" | "hold" | "decline";

export type InterviewRecord = {
  candidateId: string;
  responses: Record<string, string>;
  scores: Record<string, number>;
  notes: string;
  decision: InterviewDecision | null;
  updatedAt: string;
};

export type ProposalDraft = {
  id: string;
  candidateId: string;
  candidateName: string;
  scope: string[];
  approach: string[];
  timeline: { phase: string; weeks: number }[];
  price: number;
  currency: string;
  assumptions: string[];
  exclusions: string[];
  risks: string[];
  deliverables: string[];
  validUntil: string;
};

export type QuoteLine = {
  id: string;
  label: string;
  detail: string;
  amount: number;
  kind: "base" | "addon" | "complexity" | "timeline" | "team" | "fee" | "tax" | "discount";
};

export type DynamicQuote = {
  id: string;
  currency: string;
  lines: QuoteLine[];
  subtotal: number;
  platformFee: number;
  taxes: number;
  total: number;
  weeks: number;
  teamSize: number;
  note: string;
};

export type NegotiationStatus = "original" | "countered" | "accepted" | "rejected" | "expired";

export type NegotiationEntry = {
  id: string;
  author: "client" | "provider";
  authorName: string;
  status: NegotiationStatus;
  amount: number;
  currency: string;
  weeks: number;
  message: string;
  at: string;
  expiresAt: string | null;
};

export type ContractSummary = {
  id: string;
  reference: string;
  providerName: string;
  engagement: string;
  scope: string[];
  deliverables: string[];
  timeline: string;
  milestones: { name: string; amount: number; due: string; acceptance: string }[];
  payment: string;
  ip: string;
  confidentiality: string;
  cancellation: string;
  acceptance: string;
  changePolicy: string;
  currency: string;
  total: number;
};

export type CheckoutSummary = {
  id: string;
  providerName: string;
  engagement: string;
  scopeSummary: string;
  milestones: { name: string; amount: number; due: string }[];
  currency: string;
  subtotal: number;
  platformFee: number;
  taxes: number;
  total: number;
  paymentProtection: string[];
  refundPolicy: string;
  fundingMethods: { id: string; label: string; detail: string }[];
};

export type FundingResult = {
  /** Absent on older responses and the mock adapter, which mean "funded". */
  status?: "funded" | "processing";
  /** Set while the payment is open; the return page polls this id. */
  intentId?: string;
  /** Hosted checkout of the payment provider. Null with the mock gateway. */
  checkout?: {
    provider: string;
    url: string;
    clientSecret: string;
    publicKey: string;
    /** MPGS Hosted Checkout: the session to open and the gateway script to load. */
    sessionId?: string;
    scriptUrl?: string;
  } | null;
  projectId: string;
  reference: string;
  providerName: string;
  engagement: string;
  fundedAmount: number;
  currency: string;
  startDate: string;
  firstMilestone: string;
  nextStep: string;
};

/** "Low" | "Medium" | "High": the level shown instead of a "% fit". */
export function confidenceLabel(option: Pick<RoutingOption, "fit" | "estimatedConfidence">) {
  const level = option.estimatedConfidence ?? (option.fit >= 80 ? "high" : option.fit >= 60 ? "medium" : "low");
  return level === "high" ? "High" : level === "medium" ? "Medium" : "Low";
}

/** Text level for the brief's 0-100 confidence; the number itself is never shown. */
export function briefConfidenceLabel(confidence: number) {
  return confidence >= 75 ? "High" : confidence >= 50 ? "Medium" : "Low";
}

/** One figure (min == max) reads "about N"; no currency named reads "currency not stated". */
export function budgetText(
  brief: Pick<ExtractedBrief, "budgetMin" | "budgetMax" | "currency" | "currencyKnown">,
  fmt: (value: number) => string,
  tr: (text: string) => string,
) {
  const unit = brief.currencyKnown === false || !brief.currency ? ` (${tr("currency not stated")})` : ` ${tr(brief.currency)}`;
  const amount =
    brief.budgetMin === brief.budgetMax
      ? `${tr("about")} ${fmt(brief.budgetMax)}`
      : `${fmt(brief.budgetMin)} – ${fmt(brief.budgetMax)}`;
  return amount + unit;
}

export type PaymentStatus = {
  intentId: string;
  status: "requires_payment" | "processing" | "succeeded" | "failed" | "refunded" | "needs_review";
  reference: string;
  amount: string;
  currency: string;
  milestoneId: string;
};

export type PaymentLinkView = {
  id: string;
  token: string;
  title: string;
  description: string;
  amount: string;
  currency: string;
  status: "active" | "paid" | "cancelled" | "expired";
  expiresAt: string | null;
  provider?: string;
};
