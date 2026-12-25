import { createFileRoute } from "@tanstack/react-router";

import { DocumentsView } from "@/features/platform/documents";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/documents")({
  head: () => ({
    meta: [
      { title: headText("Documents — USAM") },
      { name: "description", content: headText("Files, versions, permissions and activity for every engagement.") },
      { property: "og:title", content: headText("Documents — USAM") },
      { property: "og:description", content: headText("Files, versions, permissions and activity for every engagement.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: DocumentsView,
});
