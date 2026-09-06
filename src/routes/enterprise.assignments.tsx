import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/enterprise/assignments")({
  head: () => meta("Assignments — Ovria workforce OS", "Who is assigned where, for how long, at what cost."),
  component: () => (
    <OrgSectionPage
      persona="enterprise"
      sectionKey="assignments"
      title="Assignments"
      description="Who is assigned where, for how long, at what cost."
    />
  ),
});
