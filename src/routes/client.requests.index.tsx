import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/client/requests/")({
  head: () => meta("Requests — Ovria client workspace", "Every problem you have submitted and where it is in the pipeline."),
  component: () => (
    <OrgSectionPage
      persona="client"
      sectionKey="requests"
      title="Requests"
      description="Every problem you have submitted and where it is in the pipeline."
    />
  ),
});
