/**
 * Staff API for the admin control centre (Spec 12): moderation, finance console, flags, config,
 * audit export, support inbox, help centre CMS and staff MFA status.
 *
 * Every write needs a written reason; the server also asks for MFA and, for money and config, a
 * fresh step-up. The transport shows the password prompt on a 403 STEP_UP_REQUIRED and retries.
 */
import { apiList, apiRequest } from "./api-client";
import type { StaffListQuery } from "./staff";

// ── Moderation (apps/marketplace/moderation.py) ──────────────────────────────
export type ModerationAction = "approve" | "reject" | "hide" | "restore";
export type AiScreen = {
  decision: "allow" | "review" | "block" | string | null;
  reasons: { policy: string; evidence: string }[];
  suggestedFix: string | null;
  source: "rules" | "ai" | string;
};
export type ModerationCard = {
  id: string;
  title: string;
  slug: string;
  providerId: string;
  providerName: string;
  status: "review" | "published" | "paused" | string;
  submittedAt: string;
  reviewDueAt: string;
  lastDecision: { action: string; reason: string; at: string; toStatus: string } | null;
  /** Advice only. Staff decide; a missing screen means none has run. */
  aiScreen: AiScreen | null;
};

// ── Finance ──────────────────────────────────────────────────────────────────
export type FinIntent = {
  uuid: string;
  reference: string;
  gateway: string;
  method: string;
  amount: string;
  currency: string;
  status: string;
  created_at: string;
};
export type FinOrder = {
  uuid: string;
  provider_name: string;
  engagement: string;
  currency: string;
  subtotal: string;
  platform_fee: string;
  total: string;
  status: string;
  created_at: string;
};
export type FinLedgerTx = {
  uuid: string;
  reference: string;
  kind: string;
  memo: string;
  created_at: string;
  entries: { account: string; debit: string; credit: string }[];
};
export type FinMismatch = {
  uuid: string;
  provider: string;
  mismatch_type: string;
  payment_reference: string;
  provider_reference: string;
  detail: string;
  status: string;
  created_at: string;
};
export type FinRefund = {
  uuid: string;
  order_reference: string;
  amount_requested: string;
  amount_approved: string;
  currency: string;
  status: string;
  reason: string;
  created_at: string;
  /** uuid of the open approval request, when one exists */
  pending_approval: string | null;
};
export type FinBatch = {
  uuid: string;
  reference: string;
  currency: string;
  total_amount: string;
  item_count: number;
  status: string;
  maker: string | null;
  checker: string | null;
  approved_at: string | null;
  created_at: string;
};
export type FinApproval = {
  uuid: string;
  action: string;
  resource_type: string;
  resource_id: string;
  payload: Record<string, string>;
  status: "pending" | "executed" | "rejected";
  maker: string;
  maker_reason: string;
  checker: string | null;
  checker_reason: string;
  decided_at: string | null;
  created_at: string;
};

// ── Flags and config ─────────────────────────────────────────────────────────
export type FlagRow = {
  key: string;
  kind: "switch" | "env" | "ai_engine";
  group: string;
  labelEn: string;
  labelAr: string;
  editable: boolean;
  value: boolean | string;
  envValue: boolean | string | null;
  /** true/false when a staff override exists, null when the environment value applies */
  override: boolean | null;
  detail?: { adapter: string; model: string };
};
export type FeeValues = Record<string, string>;
export type RuntimeSection = "ai_budgets" | "exploration" | "ranking" | "payout_schedule";
export type RuntimeConfigView = {
  aiBudgets: { values: Record<string, number>; max: string };
  explorationShare: { value: number; max: number };
  ranking: {
    current: { version: string; weights: Record<string, number> } | null;
    keys: string[];
    max: string;
  };
  payoutSchedule: { dayOfWeek: string; hour: string; enabled: boolean; timezone: string } | null;
};
export type ConfigView = {
  fees: {
    values: FeeValues;
    currency: string;
    limits: Record<string, [string, string]>;
    saved: boolean;
  };
  runtime: RuntimeConfigView;
  note: string;
};

// ── Reviews, messages, profiles (apps/marketplace/content_moderation.py) ─────
export type ContentKind = "review" | "message" | "profile";
export type ContentAction = "approve" | "reject" | "hide" | "restore" | "dismiss" | "remove";
export type ContentCard = {
  kind: ContentKind;
  id: string;
  status: string;
  title: string;
  author: string;
  excerpt: string;
  createdAt: string;
  screen: AiScreen | null;
  lastDecision: { action: string; reason: string; toStatus: string } | null;
};

// ── Audit ────────────────────────────────────────────────────────────────────
export type AuditRow = {
  uuid: string;
  actor_id: string | null;
  actor_type: string;
  action: string;
  resource_type: string;
  resource_id: string;
  reason: string;
  request_id: string;
  created_at: string;
};

// ── Support ──────────────────────────────────────────────────────────────────
export type SlaState = "ok" | "due_soon" | "breached" | "met" | null;
export type SupportTicketRow = {
  uuid: string;
  subject: string;
  category: string;
  priority: "low" | "normal" | "high" | "urgent";
  status: "open" | "pending" | "resolved" | "closed";
  customer: string;
  assignee: string | null;
  created_at: string;
  first_response_at: string | null;
  resolved_at: string | null;
  sla: {
    firstResponse: SlaState;
    resolution: SlaState;
    firstResponseDueAt: string | null;
    resolutionDueAt: string | null;
  };
};
export type SupportTicketDetail = SupportTicketRow & {
  messages: { id: string; author: string; authorRole?: string; at: string; body: string }[];
  resolution: string;
};

// ── Help centre ──────────────────────────────────────────────────────────────
export type HelpArticleRow = {
  uuid: string;
  slug: string;
  category: string;
  title_en: string;
  title_ar: string;
  excerpt_en: string;
  excerpt_ar: string;
  status: "draft" | "published" | "archived";
  source: "human" | "ai";
  published_at: string | null;
  updated_at: string;
};
export type HelpArticleDetail = HelpArticleRow & { body_en: string; body_ar: string };
export type HelpArticleInput = Partial<
  Pick<
    HelpArticleDetail,
    | "slug"
    | "category"
    | "title_en"
    | "title_ar"
    | "excerpt_en"
    | "excerpt_ar"
    | "body_en"
    | "body_ar"
  >
>;

// ── Staff MFA ────────────────────────────────────────────────────────────────
export type MfaStatus = {
  required: boolean;
  unenrolled: number;
  readyToRequire: boolean;
  staff: {
    uuid: string;
    email: string;
    role: string;
    isSuperuser: boolean;
    lastLogin: string | null;
    enrolled: boolean;
  }[];
};

const post = <T>(path: string, body: unknown = {}) => apiRequest<T>(path, { method: "POST", body });

export const staffControl = {
  // moderation
  moderationQueue: async (status: string): Promise<ModerationCard[]> => {
    const page = await apiList<ModerationCard>("/staff/moderation/services", { query: { status } });
    return page.results;
  },
  moderate: (id: string, action: ModerationAction, reason: string) =>
    post<ModerationCard>(`/staff/moderation/services/${id}/decision`, { action, reason }),

  // finance (reads)
  intents: (q: StaffListQuery) => apiList<FinIntent>("/staff/finance/intents", { query: q }),
  orders: (q: StaffListQuery) => apiList<FinOrder>("/staff/finance/orders", { query: q }),
  ledger: (q: StaffListQuery) => apiList<FinLedgerTx>("/staff/finance/ledger", { query: q }),
  mismatches: (q: StaffListQuery) =>
    apiList<FinMismatch>("/staff/finance/mismatches", { query: q }),
  refunds: (q: StaffListQuery) => apiList<FinRefund>("/staff/finance/refunds", { query: q }),
  batches: (q: StaffListQuery) => apiList<FinBatch>("/staff/finance/payout-batches", { query: q }),
  approvals: (q: StaffListQuery) => apiList<FinApproval>("/staff/finance/approvals", { query: q }),
  // finance (money actions: step-up + reason; a second person approves)
  requestRefundExecution: (uuid: string, reason: string) =>
    post<{ approvalRequest: string }>(`/refunds/${uuid}/execute`, { reason }),
  decideApproval: (uuid: string, decision: "approve" | "reject", reason: string) =>
    post<FinApproval>(`/staff/finance/approvals/${uuid}/decision`, { decision, reason }),
  buildBatch: (reason: string) =>
    post<{ uuid: string; status: string }>("/staff/finance/payout-batches/build", { reason }),
  batchAction: (uuid: string, act: "approve" | "export" | "paid" | "cancel", reason: string) =>
    post<{ uuid: string; status: string; csv?: string }>(
      `/staff/finance/payout-batches/${uuid}/${act}`,
      { reason },
    ),

  // flags and config
  flags: async (): Promise<FlagRow[]> =>
    (await apiRequest<{ flags: FlagRow[] }>("/staff/flags")).flags,
  setFlag: (key: string, value: boolean | null, reason: string) =>
    post<FlagRow>(`/staff/flags/${encodeURIComponent(key)}`, { value, reason }),
  config: () => apiRequest<ConfigView>("/staff/config"),
  saveFees: (values: Record<string, string>, reason: string) =>
    apiRequest<{ values: FeeValues }>("/staff/config", {
      method: "PATCH",
      body: { ...values, reason },
    }),

  saveRuntime: (section: RuntimeSection, values: Record<string, unknown>, reason: string) =>
    apiRequest<{ section: string; values: unknown }>("/staff/config/runtime", {
      method: "PATCH",
      body: { section, values, reason },
    }),

  // content moderation: reviews, chat messages, profiles
  contentQueue: async (kind: ContentKind, status: string): Promise<ContentCard[]> =>
    (await apiList<ContentCard>("/staff/moderation/content", { query: { kind, status } })).results,
  moderateContent: (kind: ContentKind, id: string, action: ContentAction, reason: string) =>
    apiRequest<ContentCard>(`/staff/moderation/content/${kind}/${id}/decision`, {
      method: "POST",
      body: { action, reason },
    }),

  // audit
  audit: (q: StaffListQuery) => apiList<AuditRow>("/staff/audit", { query: q }),
  exportAudit: (q: StaffListQuery) =>
    apiRequest<{ filename: string; csv: string; count: number; truncated: boolean }>(
      "/staff/audit/export",
      { query: q },
    ),

  // support
  tickets: (q: StaffListQuery) => apiList<SupportTicketRow>("/staff/support/tickets", { query: q }),
  ticket: (uuid: string) => apiRequest<SupportTicketDetail>(`/staff/support/tickets/${uuid}`),
  ticketAct: (
    uuid: string,
    act: "reply" | "assign" | "status" | "priority",
    body: Record<string, unknown>,
  ) => post<SupportTicketDetail>(`/staff/support/tickets/${uuid}/${act}`, body),

  // help centre
  articles: (q: StaffListQuery) => apiList<HelpArticleRow>("/staff/help/articles", { query: q }),
  article: (uuid: string) => apiRequest<HelpArticleDetail>(`/staff/help/articles/${uuid}`),
  createArticle: (input: HelpArticleInput) =>
    post<HelpArticleDetail>("/staff/help/articles/create", input),
  updateArticle: (uuid: string, input: HelpArticleInput) =>
    apiRequest<HelpArticleDetail>(`/staff/help/articles/${uuid}/edit`, {
      method: "PATCH",
      body: input,
    }),
  articleAct: (uuid: string, act: "publish" | "unpublish" | "archive") =>
    post<HelpArticleDetail>(`/staff/help/articles/${uuid}/${act}`),

  // staff MFA
  mfaStatus: () => apiRequest<MfaStatus>("/staff/mfa-status"),
};
