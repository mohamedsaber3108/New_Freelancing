import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/client/consultations")({
  head: () => meta("Consultations — Ovria client workspace", "Diagnosis sessions and what they turned into."),
  component: () => (
    <OrgSectionPage
      persona="client"
      sectionKey="consultations"
      title="Consultations"
      description="Diagnosis sessions and what they turned into."
    />
  ),
});
