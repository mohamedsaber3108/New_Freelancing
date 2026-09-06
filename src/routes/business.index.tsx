import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/business/")({
  head: () => meta("Business overview — Ovria business workspace", "External workforce, spend and delivery in one control surface."),
  component: () => (
    <OrgSectionPage
      persona="business"
      sectionKey="index"
      title="Business overview"
      description="External workforce, spend and delivery in one control surface."
    />
  ),
});
