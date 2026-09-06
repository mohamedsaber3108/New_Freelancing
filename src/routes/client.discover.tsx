import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/client/discover")({
  head: () => meta("Start from a problem — Ovria client workspace", "Describe the outcome you need and let the router shape the work."),
  component: () => (
    <OrgSectionPage
      persona="client"
      sectionKey="discover"
      title="Start from a problem"
      description="Describe the outcome you need and let the router shape the work."
    />
  ),
});
