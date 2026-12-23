/** Business OS (Spec 11 req 4): shapes returned by /organizations/{id}/... and /finance/org/... */

export type Membership = {
  id: string;
  organization: { id: string; name: string; type: string };
  role: string;
  status: string;
  is_primary: boolean;
};

export type ApprovalPolicy = {
  id: string;
  action: string;
  threshold: string;
  currency: string;
  approverRoles: string[];
  isActive: boolean;
};

export type ApprovalRequest = {
  id: string;
  action: string;
  reference: string;
  amount: string;
  currency: string;
  status: "pending" | "approved" | "rejected" | "cancelled";
  requestedBy: string | null;
  decidedBy: string | null;
  decidedAt: string | null;
  note: string;
  createdAt: string;
  approverRoles: string[];
};

export type BudgetStatus = {
  id: string;
  name: string;
  scope: "organization" | "project";
  projectId: string | null;
  amount: string;
  currency: string;
  period: "monthly" | "quarterly" | "total";
  periodLabel: string;
  alertPct: number;
  hardStop: boolean;
  hardStopPct: number;
  spent: string;
  percent: number;
  state: "ok" | "alert" | "stopped";
};

export type SpendGroup = { key: string; currency: string; amount: string; payments: number };

export type SpendAnalytics = {
  total: { currency: string; amount: string }[];
  byProvider: SpendGroup[];
  byCategory: SpendGroup[];
  byProject: SpendGroup[];
  byMonth: SpendGroup[];
  teamBreakdown: null;
};

export type PoolEntry = {
  id: string;
  providerId: string;
  name: string;
  headline: string;
  tags: string[];
  note: string;
};

export type PoolSearchResult = {
  providerId: string;
  name: string;
  headline: string;
  rating: number;
  inPool: boolean;
  tags: string[];
};

export type ConsolidatedInvoice = {
  organization: string;
  period: string;
  legalDocument: false;
  lines: {
    number: string;
    date: string | null;
    project: string;
    kind: string;
    amount: string;
    currency: string;
    status: string;
  }[];
  totals: { currency: string; amount: string }[];
};
