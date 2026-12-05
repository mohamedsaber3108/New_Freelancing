/** Read-only staff API (apps/staffapi). The backend checks staff status, permission and MFA per call. */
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

export const staffService = {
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
