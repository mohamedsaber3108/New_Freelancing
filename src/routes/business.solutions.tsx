import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/business/solutions")({
  head: () => meta("Solutions — Ovria business workspace", "Recommended and running solution engagements."),
  component: () => (
    <OrgSectionPage
      persona="business"
      sectionKey="solutions"
      title="Solutions"
      description="Recommended and running solution engagements."
    />
  ),
});
