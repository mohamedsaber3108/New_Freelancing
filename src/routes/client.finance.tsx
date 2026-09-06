import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/client/finance")({
  head: () => meta("Finance — Ovria client workspace", "Funding, releases, fees and credits."),
  component: () => (
    <OrgSectionPage
      persona="client"
      sectionKey="finance"
      title="Finance"
      description="Funding, releases, fees and credits."
    />
  ),
});
