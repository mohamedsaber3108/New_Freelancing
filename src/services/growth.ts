import { DEVICE_ID_HEADER, getDeviceId } from "@/lib/growth/device-id";
import type { ClientEvent } from "@/lib/growth/track";

import { apiRequest } from "./api-client";

export type ReferralSummary =
  | { enabled: false }
  | { enabled: true; code: string; referred: number; pending: number; rewarded: number };

export const growthService = {
  referralMe: () => apiRequest<ReferralSummary>("/growth/referrals/me"),
  /** Adds the browser's device id so the server can spot one device creating many accounts. */
  attachReferral: (code: string) => {
    const device = getDeviceId();
    return apiRequest<{ status: string }>("/growth/referrals/attach", {
      method: "POST",
      body: { code },
      ...(device ? { headers: { [DEVICE_ID_HEADER]: device } } : {}),
    });
  },
  /** Fire and forget. The server keeps the event only when the user granted analytics consent. */
  track: (name: ClientEvent) =>
    apiRequest<{ recorded: boolean }>("/growth/analytics/events", { method: "POST", body: { name } }).catch(
      () => undefined,
    ),
};
