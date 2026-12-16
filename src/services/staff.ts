/** Staff API (apps/staffapi). The backend checks staff status, permission and MFA per call. */
import { apiList, apiRequest } from "./api-client";

export type StaffMetricKey =
  "open_briefs" | "active_contracts" | "open_disputes" | "verification_queue" | "escrow_held";

/** One overview number. `value` is null (with a `reason`) when it cannot be computed honestly. */
export type StaffMetric = {
  key: StaffMetricKey;
  /** A count, or a decimal string for money. */
  value: number | string | null;
  reason: string | null;
  /** Currency code for money metrics, else null. */
  unit: string | null;
  definition: string;
  as_of: string;
};

export type StaffUserRow = {
  uuid: string;
  email: string;
  first_name: string;
  last_name: string;
  role: string;
  status: string;
  is_active: boolean;
  is_staff: boolean;
  email_verified: boolean;
  date_joined: string;
  last_login: string | null;
};

export type StaffUserOrganisation = {
  uuid: string;
  name: string;
  role: string;
  status: string;
  is_owner: boolean;
};

export type StaffRiskSignal = {
  uuid: string;
  signal: string;
  severity: "low" | "medium" | "high" | string;
  detail: string;
  resolved: boolean;
  created_at: string;
};
export type StaffUserSession = {
  uuid: string;
  device: string;
  browser: string;
  last_active: string;
  revoked: boolean;
};
export type StaffUserDetail = StaffUserRow & {
  organisations: StaffUserOrganisation[];
  risk_signals: StaffRiskSignal[];
  sessions: StaffUserSession[];
};

export type StaffOrganizationRow = {
  uuid: string;
  name: string;
  legal_name: string;
  org_type: string;
  country: string;
  is_active: boolean;
  member_count: number;
  created_at: string;
};

export type StaffVerificationRow = {
  uuid: string;
  user: string;
  user_email: string;
  tier: string;
  status: string;
  created_at: string;
};

export type StaffVerificationEvidence = StaffVerificationRow & { note: string };

export type GrowthFunnelStep = { step: string; users: number; conversion: number | null };
export type GrowthFunnel = {
  steps: string[];
  weeks: { week: string; steps: GrowthFunnelStep[] }[];
  cohorts: { week: string; size: number; retained: number[] }[];
};
export type ReferralReviewRow = {
  uuid: string;
  status: string;
  flags: string[];
  referrer: string;
  referred: string;
  createdAt: string;
};
export type LifecycleRuleRow = {
  uuid: string;
  key: string;
  trigger: string;
  delayHours: number;
  channel: "in_app" | "email";
  contentSource: "template" | "ai";
  maxPerUser: number;
  weeklyCap: number;
  enabled: boolean;
  drafts: number;
};

export type StaffEngine = {
  name: string;
  queue: "critical" | "default" | "ai" | "bulk";
  timeout_s: number;
  max_retries: number;
  budget: string;
  last_run_at: string | null;
  /** 0 to 1, or null when no run finished in the last 24 hours. */
  success_rate_24h: number | null;
  p95_duration_ms: number | null;
  dead_letter_count: number;
};

export type StaffAiRow = {
  calls: number;
  /** Decimal string, USD. */
  cost_usd: string;
  tokens_in: number;
  tokens_out: number;
  tokens_cached: number;
  /** 0 to 1, or null when there were no calls. */
  cache_hit_rate: number | null;
  failure_rate: number | null;
  budget_refusals: number;
};

export type StaffAiOverview = {
  days: number;
  totals: StaffAiRow;
  by_day: (StaffAiRow & { date: string })[];
  by_engine: (StaffAiRow & { engine: string })[];
  by_model: (StaffAiRow & { model: string })[];
  budgets: {
    scope: string;
    period: string;
    limit_usd: string;
    spent_usd: string;
    reserved_usd: string;
  }[];
  engines: {
    engine: string;
    adapter: string;
    model: string;
    enabled: boolean;
    eval_threshold: number;
  }[];
  evals: {
    engine: string;
    cases: number;
    arabic_cases: number;
    baseline_score: number | null;
    floor: number | null;
  }[];
};

export type StaffEngineRun = {
  uuid: string;
  engine: string;
  status: string;
  attempts: number;
  idem_key: string;
  error: string;
  duration_ms: number;
  created_at: string;
  finished_at: string | null;
};

export type StaffListQuery = Record<string, string | number | boolean | undefined>;

export const staffService = {
  users: (query: StaffListQuery) => apiList<StaffUserRow>("/staff/users", { query }),
  user: (uuid: string) => apiRequest<StaffUserDetail>(`/staff/users/${uuid}`),
  /** Suspend or unsuspend. Needs a fresh step-up (the transport asks for the password). */
  setSuspended: (uuid: string, suspend: boolean, reason: string) =>
    apiRequest<{ uuid: string; status: string; is_active: boolean }>(
      `/staff/users/${uuid}/${suspend ? "suspend" : "unsuspend"}`,
      { method: "POST", body: { reason } },
    ),
  organizations: (query: StaffListQuery) =>
    apiList<StaffOrganizationRow>("/staff/organizations", { query }),
  verifications: (query: StaffListQuery) =>
    apiList<StaffVerificationRow>("/staff/verifications", { query }),
  /** Reading the evidence writes an audit row on the server, every time. */
  evidence: (uuid: string) =>
    apiRequest<StaffVerificationEvidence>(`/staff/verifications/${uuid}/evidence`),
  decide: (uuid: string, decision: "approve" | "reject", reason: string) =>
    apiRequest<{ uuid: string; status: string }>(`/staff/verifications/${uuid}/decision`, {
      method: "POST",
      body: { decision, reason },
    }),
  engines: async (): Promise<StaffEngine[]> => {
    const body = await apiRequest<{ engines: StaffEngine[] }>("/staff/engines");
    return body.engines;
  },
  growthFunnel: (weeks = 8) =>
    apiRequest<GrowthFunnel>("/staff/growth/funnel", { query: { weeks } }),
  lifecycleRules: async (): Promise<LifecycleRuleRow[]> => {
    const body = await apiRequest<{ rules: LifecycleRuleRow[] }>("/staff/growth/lifecycle-rules");
    return body.rules;
  },
  /** A rule produces nothing until staff turn it on here; the reason is audited. */
  setLifecycleRule: (uuid: string, enabled: boolean, reason: string) =>
    apiRequest<LifecycleRuleRow>(`/staff/growth/lifecycle-rules/${uuid}/enabled`, {
      method: "POST",
      body: { enabled, reason },
    }),
  heldReferrals: async (): Promise<ReferralReviewRow[]> => {
    const body = await apiRequest<{ results: ReferralReviewRow[] }>("/staff/growth/referrals", {
      query: { status: "held" },
    });
    return body.results;
  },
  /** Release or reject a held referral. Needs a fresh step-up; the reason is audited. */
  reviewReferral: (uuid: string, decision: "release" | "reject", reason: string) =>
    apiRequest<ReferralReviewRow>(`/staff/growth/referrals/${uuid}/review`, {
      method: "POST",
      body: { decision, reason },
    }),
  aiOverview: () => apiRequest<StaffAiOverview>("/staff/ai/overview"),
  engineRuns: (query: StaffListQuery) => apiList<StaffEngineRun>("/staff/engine-runs", { query }),
  /** Re-queue a failed run. Needs a fresh step-up (the transport asks for the password). */
  retryEngineRun: (uuid: string, reason: string) =>
    apiRequest<{ uuid: string; status: string }>(`/staff/engine-runs/${uuid}/retry`, {
      method: "POST",
      body: { reason },
    }),
  /** Total rows of one staff list. Asks for one row, reads `count`. */
  count: async (path: string): Promise<number> => {
    const page = await apiList<unknown>(path, { query: { page_size: 1 } });
    return page.count;
  },
  /** Overview numbers (needs the `admin.access` permission). */
  metrics: async (): Promise<StaffMetric[]> => {
    const body = await apiRequest<{ metrics: StaffMetric[] }>("/staff/metrics/");
    return body.metrics;
  },
};
