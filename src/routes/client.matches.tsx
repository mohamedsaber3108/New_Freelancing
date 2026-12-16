import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { ShortlistPanel } from "@/features/discovery/shortlist-status";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/client/matches")({
  head: () => meta("Matches — USAM client workspace", "Ranked providers with the reasoning behind every score."),
  component: () => (
    <OrgSectionPage
      persona="client"
      sectionKey="matches"
      title="Matches"
      description="Ranked providers with the reasoning behind every score."
    >
      <ShortlistPanel />
    </OrgSectionPage>
  ),
});
