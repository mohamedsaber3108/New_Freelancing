import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/enterprise/workforce")({
  head: () => meta("Workforce — Ovria workforce OS", "Internal talent, freelancers, agencies, vendors and teams in one register."),
  component: () => (
    <OrgSectionPage
      persona="enterprise"
      sectionKey="workforce"
      title="Workforce"
      description="Internal talent, freelancers, agencies, vendors and teams in one register."
    />
  ),
});
