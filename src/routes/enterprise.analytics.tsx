import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/enterprise/analytics")({
  head: () => meta("Workforce analytics — Ovria workforce OS", "Time to hire, project success, provider performance, outcomes and savings."),
  component: () => (
    <OrgSectionPage
      persona="enterprise"
      sectionKey="analytics"
      title="Workforce analytics"
      description="Time to hire, project success, provider performance, outcomes and savings."
    />
  ),
});
