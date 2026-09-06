import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/client/teams")({
  head: () => meta("Teams — Ovria client workspace", "Squads and agencies engaged by your organisation."),
  component: () => (
    <OrgSectionPage
      persona="client"
      sectionKey="teams"
      title="Teams"
      description="Squads and agencies engaged by your organisation."
    />
  ),
});
