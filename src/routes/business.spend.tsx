import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/business/spend")({
  head: () => meta("Spend — Ovria business workspace", "Total, department, project, provider, category, trend and variance."),
  component: () => (
    <OrgSectionPage
      persona="business"
      sectionKey="spend"
      title="Spend"
      description="Total, department, project, provider, category, trend and variance."
    />
  ),
});
