import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/client/invoices")({
  head: () => meta("Invoices — Ovria client workspace", "Issued, paid and upcoming invoices."),
  component: () => (
    <OrgSectionPage
      persona="client"
      sectionKey="invoices"
      title="Invoices"
      description="Issued, paid and upcoming invoices."
    />
  ),
});
