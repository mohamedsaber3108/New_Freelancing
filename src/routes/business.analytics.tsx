import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/business/analytics")({
  head: () => meta("Analytics — Ovria business workspace", "Time to hire, project success, spend, provider performance and savings."),
  component: () => (
    <OrgSectionPage
      persona="business"
      sectionKey="analytics"
      title="Analytics"
      description="Time to hire, project success, spend, provider performance and savings."
    />
  ),
});
