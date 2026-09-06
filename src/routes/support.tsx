import { createFileRoute } from "@tanstack/react-router";

import { SupportView } from "@/features/platform/support";

export const Route = createFileRoute("/support")({
  head: () => ({
    meta: [
      { title: "Support — Ovria" },
      { name: "description", content: "Help center, FAQs, tickets, resolution and escalation." },
      { property: "og:title", content: "Support — Ovria" },
      { property: "og:description", content: "Help center, FAQs, tickets, resolution and escalation." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: SupportView,
});
