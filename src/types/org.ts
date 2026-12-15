/**
 * Operational workspace types (Client OS, Business OS, Enterprise Workforce OS,
 * and the shared project workspace). Shapes mirror the future Django REST
 * payloads so UI never changes when the mock adapter is swapped out.
 */

export type OrgPersona = "client" | "business" | "enterprise";

export type Health = "healthy" | "at_risk" | "blocked" | "critical";
export type RiskLevel = "low" | "medium" | "high";

export type MetricItem = {
  label: string;
  value: string;
  hint?: string;
  trend?: string;
};

export type ListItem = {
  id: string;
  title: string;
  subtitle?: string | undefined;
  meta?: string[];
  status?: string;
  risk?: RiskLevel;
  progress?: number;
  to?: string;
};

export type TableRow = { id: string; cells: string[]; status?: string };

export type ConfirmableAction = {
  id: string;
  label: string;
  title: string;
  description: string;
  acknowledgement: string;
  confirmLabel: string;
  details?: { label: string; value: string }[];
};

export type IntegrationCategory =
  | "HRIS"
  | "ATS"
  | "ERP"
  | "CRM"
  | "Accounting"
  | "Project management"
  | "Calendar"
  | "Communication"
  | "Identity"
  | "Payments";

export type Integration = {
  id: string;
  name: string;
  category: IntegrationCategory;
  description: string;
  status: "connected" | "available" | "attention";
  connectedAt?: string;
  owner?: string;
};

export type KanbanCard = {
  id: string;
  title: string;
  assignee: string;
  priority: "low" | "medium" | "high" | "urgent";
  due: string;
  dependsOn?: string;
};

export type Block =
  | { kind: "metrics"; title?: string | undefined; items: MetricItem[] }
  | { kind: "keyvalues"; title: string; description?: string | undefined; items: { label: string; value: string }[] }
  | { kind: "list"; title: string; description?: string | undefined; items: ListItem[]; emptyLabel?: string }
  | {
      kind: "table";
      title: string;
      description?: string | undefined;
      columns: string[];
      rows: TableRow[];
      emptyLabel?: string | undefined;
    }
  | { kind: "bars"; title: string; description?: string | undefined; items: { label: string; value: number; max: number; hint?: string }[] }
  | { kind: "timeline"; title: string; items: { id: string; title: string; at: string; detail: string }[] }
  | { kind: "ai"; title: string; summary: string; points: string[] }
  | { kind: "actions"; title: string; description?: string | undefined; items: ConfirmableAction[] }
  | { kind: "notes"; title: string; items: string[] }
  | { kind: "integrations"; title: string; description?: string | undefined; items: Integration[] }
  | { kind: "kanban"; title: string; columns: { name: string; cards: KanbanCard[] }[] };

export type OrgSection = {
  key: string;
  persona: OrgPersona;
  title: string;
  description: string;
  blocks: Block[];
};

/* ------------------------------- client OS -------------------------------- */

export type ClientRequest = {
  id: string;
  reference: string;
  title: string;
  problem: string;
  status: "draft" | "in_discovery" | "matching" | "quoted" | "approved" | "in_delivery" | "closed";
  budget: string;
  timeline: string;
  createdAt: string;
  owner: string;
  approval: { required: boolean; approver: string; status: "pending" | "approved" | "rejected"; note: string };
  clarifications: { id: string; question: string; answer: string }[];
  recommendedRoutes: { id: string; label: string; rationale: string; fit: number; price: string }[];
  quotes: { id: string; provider: string; price: string; timeline: string; includes: string[]; risk: RiskLevel }[];
  matches: { id: string; name: string; type: string; score: number; why: string[]; rate: string }[];
  activity: { id: string; title: string; at: string; detail: string }[];
};

/* ---------------------------- project workspace ---------------------------- */

export type Milestone = {
  id: string;
  name: string;
  due: string;
  progress: number;
  amount: string;
  payment: "unfunded" | "funded" | "released" | "refunded";
  acceptance: "pending" | "in_review" | "accepted";
  /** When the platform accepts for the client if nobody answers. Null when no timer runs. */
  autoReleaseAt?: string | null;
  deliverables: string[];
};

export type Deliverable = {
  id: string;
  name: string;
  milestone: string;
  submittedAt: string;
  status: "submitted" | "in_review" | "revision_requested" | "accepted" | "rejected";
  reviewer: string;
  note: string;
};

export type ChangeRequest = {
  id: string;
  title: string;
  originalScope: string;
  requestedChange: string;
  timelineImpact: string;
  budgetImpact: string;
  dependencies: string[];
  status: "pending" | "approved" | "rejected";
  raisedBy: string;
};

export type ProjectRisk = {
  id: string;
  title: string;
  severity: RiskLevel;
  probability: number;
  impact: string;
  owner: string;
  mitigation: string;
  aiRecommendation: string;
};

export type Outcome = {
  metric: string;
  baseline: string;
  target: string;
  current: string;
  measurement: string;
  evidence: string[];
  dependencies: string[];
  confidence: number;
  acceptance: "not_started" | "measuring" | "ready_for_review" | "verified";
};

export type ProjectWorkspace = {
  id: string;
  name: string;
  client: string;
  provider: string;
  engagementType: string;
  health: Health;
  healthExplanation: string;
  progress: number;
  startedAt: string;
  dueAt: string;
  summary: string;
  metrics: MetricItem[];
  timeline: { id: string; title: string; at: string; detail: string }[];
  tasks: { name: string; cards: KanbanCard[] }[];
  milestones: Milestone[];
  deliverables: Deliverable[];
  files: { id: string; name: string; size: string; owner: string; at: string; room: "shared" | "data_room" }[];
  messages: { id: string; author: string; at: string; body: string }[];
  meetings: { id: string; title: string; at: string; attendees: string[] }[];
  approvals: { id: string; title: string; requestedBy: string; due: string; status: "pending" | "approved" | "rejected" }[];
  changeRequests: ChangeRequest[];
  qa: { id: string; check: string; status: "passed" | "failed" | "pending"; detail: string }[];
  risks: ProjectRisk[];
  dependencies: { id: string; title: string; owner: string; status: string; blocks: string }[];
  activity: { id: string; title: string; at: string; detail: string }[];
  aiPm: {
    summary: string;
    changed: string[];
    late: string[];
    blocked: string[];
    riskPrediction: string;
    recommendedActions: string[];
    resourceIssue: string;
    deadlinePrediction: string;
  };
  contract: { id: string; type: string; signedAt: string; value: string; terms: string[] };
  finance: {
    milestones: { label: string; amount: string; status: string }[];
    invoices: { id: string; amount: string; status: string; due: string }[];
    payments: { id: string; amount: string; method: string; at: string }[];
    fees: string;
    payouts: string;
    refunds: string;
    credits: string;
  };
  outcome: Outcome;
};

/* --------------------------- org administration ---------------------------- */

export type OrgMember = {
  id: string;
  name: string;
  email: string;
  role: "owner" | "admin" | "manager" | "member" | "viewer" | "finance" | "procurement";
  department: string;
  team: string;
  status: "active" | "invited" | "suspended";
  permissions: string[];
};

export type Workspace = { id: string; name: string; persona: OrgPersona; plan: string };

export type Dispute = {
  id: string;
  project: string;
  reason: string;
  status: "open" | "evidence" | "mediation" | "escalated" | "resolved";
  openedAt: string;
  amount: string;
  evidence: string[];
  deliverables: string[];
  messages: { id: string; author: string; at: string; body: string }[];
  timeline: { id: string; title: string; at: string; detail: string }[];
  resolution: string;
};

/* --------------------------------- procurement ----------------------------- */

export type Procurement = {
  request: {
    id: string;
    title: string;
    requester: string;
    department: string;
    budgetLine: string;
    amount: string;
    need: string;
    status: "draft" | "awaiting_approval" | "approved" | "rejected";
    createdAt: string;
  };
  approvals: { id: string; step: string; approver: string; status: string; at: string }[];
  vendors: {
    id: string;
    name: string;
    performance: string;
    risk: string;
    compliance: string;
    spendYtd: string;
    concentration: string;
  }[];
  quotes: {
    id: string;
    vendor: string;
    price: string;
    timeline: string;
    payment: string;
    warranty: string;
    includes: string[];
    excludes: string[];
  }[];
  recommendation: string;
  po: {
    number: string;
    vendor: string;
    amount: string;
    currency: string;
    terms: string;
    costCentre: string;
    deliveryDate: string;
  };
  invoice: { id: string; amount: string; status: string; due: string; milestone: string };
};
