import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/business/requests/")({
  head: () => meta("Business requests — Ovria business workspace", "Problem in, approved solution out — with budget and approval attached."),
  component: () => (
    <OrgSectionPage
      persona="business"
      sectionKey="requests"
      title="Business requests"
      description="Problem in, approved solution out — with budget and approval attached."
    />
  ),
});
