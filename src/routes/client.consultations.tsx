import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/client/consultations")({
  head: () => meta("Consultations — USAM client workspace", "Diagnosis sessions and what they turned into."),
  component: () => (
    <OrgSectionPage
      persona="client"
      sectionKey="consultations"
      title="Consultations"
      description="Diagnosis sessions and what they turned into."
    />
  ),
});
