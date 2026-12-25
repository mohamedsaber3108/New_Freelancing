import { createFileRoute } from "@tanstack/react-router";

import { AIMemoryView } from "@/features/platform/settings-views";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/settings/ai-memory")({
  head: () => ({
    meta: [
      { title: headText("AI memory — USAM") },
      { name: "description", content: headText("Control what AI can remember and access.") },
      { property: "og:title", content: headText("AI memory — USAM") },
      { property: "og:description", content: headText("Control what AI can remember and access.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: AIMemoryView,
});
