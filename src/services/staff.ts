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

export type StaffUserDetail = StaffUserRow & { organisations: StaffUserOrganisation[] };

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
