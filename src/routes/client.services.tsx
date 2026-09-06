import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/client/services")({
  head: () => meta("Services — Ovria client workspace", "Productised services you have purchased or bookmarked."),
  component: () => (
    <OrgSectionPage
      persona="client"
      sectionKey="services"
      title="Services"
      description="Productised services you have purchased or bookmarked."
    />
  ),
});
