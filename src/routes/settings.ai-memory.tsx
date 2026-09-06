import { createFileRoute } from "@tanstack/react-router";

import { AIMemoryView } from "@/features/platform/settings-views";

export const Route = createFileRoute("/settings/ai-memory")({
  head: () => ({
    meta: [
      { title: "AI memory — Ovria" },
      { name: "description", content: "Control what AI can remember and access." },
      { property: "og:title", content: "AI memory — Ovria" },
      { property: "og:description", content: "Control what AI can remember and access." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: AIMemoryView,
});
