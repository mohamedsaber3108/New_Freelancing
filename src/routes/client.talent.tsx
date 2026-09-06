import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/client/talent")({
  head: () => meta("Talent — Ovria client workspace", "Individuals you have hired, saved or are considering."),
  component: () => (
    <OrgSectionPage
      persona="client"
      sectionKey="talent"
      title="Talent"
      description="Individuals you have hired, saved or are considering."
    />
  ),
});
