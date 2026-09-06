import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/enterprise/requests")({
  head: () => meta("Requests — Ovria workforce OS", "Demand across business units, with approval and sourcing route."),
  component: () => (
    <OrgSectionPage
      persona="enterprise"
      sectionKey="requests"
      title="Requests"
      description="Demand across business units, with approval and sourcing route."
    />
  ),
});
