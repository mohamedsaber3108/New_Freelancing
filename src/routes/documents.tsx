import { createFileRoute } from "@tanstack/react-router";

import { DocumentsView } from "@/features/platform/documents";

export const Route = createFileRoute("/documents")({
  head: () => ({
    meta: [
      { title: "Documents — Ovria" },
      { name: "description", content: "Files, versions, permissions and activity for every engagement." },
      { property: "og:title", content: "Documents — Ovria" },
      { property: "og:description", content: "Files, versions, permissions and activity for every engagement." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: DocumentsView,
});
