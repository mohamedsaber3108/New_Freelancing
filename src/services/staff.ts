/** Read-only staff API (apps/staffapi). The backend checks staff status, permission and MFA per call. */
import { apiList } from "./api-client";

export const staffService = {
  /** Total rows of one staff list. Asks for one row, reads `count`. */
  count: async (path: string): Promise<number> => {
    const page = await apiList<unknown>(path, { query: { page_size: 1 } });
    return page.count;
  },
};
