import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/business/teams")({
  head: () => meta("Teams — Ovria business workspace", "Squads engaged for cross-functional delivery."),
  component: () => (
    <OrgSectionPage
      persona="business"
      sectionKey="teams"
      title="Teams"
      description="Squads engaged for cross-functional delivery."
    />
  ),
});
