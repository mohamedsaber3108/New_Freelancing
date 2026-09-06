import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/business/overview")({
  head: () => meta("Portfolio overview — Ovria business workspace", "Health, delivery and outcomes across every engagement."),
  component: () => (
    <OrgSectionPage
      persona="business"
      sectionKey="overview"
      title="Portfolio overview"
      description="Health, delivery and outcomes across every engagement."
    />
  ),
});
