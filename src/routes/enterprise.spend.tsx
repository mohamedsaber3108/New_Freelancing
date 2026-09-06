import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/enterprise/spend")({
  head: () => meta("Spend — Ovria workforce OS", "Total, departments, projects, providers, categories, trend and variance."),
  component: () => (
    <OrgSectionPage
      persona="enterprise"
      sectionKey="spend"
      title="Spend"
      description="Total, departments, projects, providers, categories, trend and variance."
    />
  ),
});
