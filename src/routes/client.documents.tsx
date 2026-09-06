import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { DocumentsView } from "@/features/platform/documents";

export const Route = createFileRoute("/client/documents")({
  head: () => meta("Documents — Ovria client workspace", "Files, versions, permissions and activity."),
  component: () => <DocumentsView persona="client" />,
});
