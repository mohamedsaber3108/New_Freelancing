/**
 * Mounted once at the root (spec 15). Does three quiet things, only against the real API:
 * keeps a ?ref= code from the link, attaches it after sign-in, and reports the two browser-side
 * funnel steps. No UI.
 */
import { useEffect } from "react";

import { eventsForChange } from "@/lib/growth/track";
import { captureReferralFromSearch, clearReferralCode, pendingReferralCode } from "@/lib/growth/referral-capture";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import { growthService } from "@/services/growth";
import { useAuthStore } from "@/stores/auth-store";
import { useEngagementStore } from "@/stores/engagement-store";

export function GrowthEffects() {
  const signedIn = useAuthStore((s) => s.status === "authenticated");

  useEffect(() => {
    captureReferralFromSearch(window.location.search);
  }, []);

  useEffect(() => {
    if (!signedIn || IS_MOCK_TRANSPORT) return;
    const code = pendingReferralCode();
    if (!code) return;
    // One try. The answer never says whether a referral was held, so there is nothing to show.
    void growthService.attachReferral(code).catch(() => undefined).finally(() => clearReferralCode());
  }, [signedIn]);

  useEffect(() => {
    if (!signedIn || IS_MOCK_TRANSPORT) return;
    const pick = (s: ReturnType<typeof useEngagementStore.getState>) => ({
      briefConfirmed: s.briefConfirmed,
      path: s.path,
    });
    return useEngagementStore.subscribe((next, prev) => {
      for (const name of eventsForChange(pick(prev), pick(next))) void growthService.track(name);
    });
  }, [signedIn]);

  return null;
}
