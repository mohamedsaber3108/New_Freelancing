import { createFileRoute } from "@tanstack/react-router";

import { ReferralPage } from "@/features/growth/referral-page";

export const Route = createFileRoute("/settings/referrals")({
  head: () => ({
    meta: [
      { title: "Invite people — USAM" },
      { name: "description", content: "Your referral code and link, and how many people joined with it." },
      { name: "robots", content: "noindex" },
    ],
  }),
  component: ReferralPage,
});
