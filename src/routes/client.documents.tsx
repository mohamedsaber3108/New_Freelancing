import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/client/documents")({
  head: () => meta("Documents — Ovria client workspace", "Contracts, briefs, reports and data room files."),
  component: () => (
    <OrgSectionPage
      persona="client"
      sectionKey="documents"
      title="Documents"
      description="Contracts, briefs, reports and data room files."
    />
  ),
});
