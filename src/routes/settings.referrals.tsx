import { createFileRoute } from "@tanstack/react-router";

import { ReferralPage } from "@/features/growth/referral-page";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/settings/referrals")({
  head: () => ({
    meta: [
      { title: headText("Invite people — USAM") },
      { name: "description", content: headText("Your referral code and link, and how many people joined with it.") },
      { name: "robots", content: "noindex" },
    ],
  }),
  component: ReferralPage,
});
