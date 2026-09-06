import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/client/retainers")({
  head: () => meta("Retainers — Ovria client workspace", "Ongoing capacity, usage and renewals."),
  component: () => (
    <OrgSectionPage
      persona="client"
      sectionKey="retainers"
      title="Retainers"
      description="Ongoing capacity, usage and renewals."
    />
  ),
});
