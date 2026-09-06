import { createFileRoute } from "@tanstack/react-router";

import { TrustCenterView } from "@/features/platform/trust";

export const Route = createFileRoute("/trust-center")({
  head: () => ({
    meta: [
      { title: "Trust & verification — Ovria" },
      { name: "description", content: "Verification tracks, trust score and what each level unlocks." },
      { property: "og:title", content: "Trust & verification — Ovria" },
      { property: "og:description", content: "Verification tracks, trust score and what each level unlocks." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: TrustCenterView,
});
