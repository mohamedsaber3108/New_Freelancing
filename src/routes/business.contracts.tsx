import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/business/contracts")({
  head: () => meta("Contracts — Ovria business workspace", "Agreements, terms, renewals and expiry."),
  component: () => (
    <OrgSectionPage
      persona="business"
      sectionKey="contracts"
      title="Contracts"
      description="Agreements, terms, renewals and expiry."
    />
  ),
});
