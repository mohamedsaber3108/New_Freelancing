import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/client/solutions")({
  head: () => meta("Solutions — Ovria client workspace", "Multi-step engagements designed around one outcome."),
  component: () => (
    <OrgSectionPage
      persona="client"
      sectionKey="solutions"
      title="Solutions"
      description="Multi-step engagements designed around one outcome."
    />
  ),
});
