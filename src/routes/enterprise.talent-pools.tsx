import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/enterprise/talent-pools")({
  head: () => meta("Talent pools — Ovria workforce OS", "Private pools with members, availability, skills, performance and spend."),
  component: () => (
    <OrgSectionPage
      persona="enterprise"
      sectionKey="talent-pools"
      title="Talent pools"
      description="Private pools with members, availability, skills, performance and spend."
    />
  ),
});
