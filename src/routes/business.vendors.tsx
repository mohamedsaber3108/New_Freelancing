import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/business/vendors")({
  head: () => meta("Vendors — Ovria business workspace", "Vendor profiles, contracts, performance, risk and spend."),
  component: () => (
    <OrgSectionPage
      persona="business"
      sectionKey="vendors"
      title="Vendors"
      description="Vendor profiles, contracts, performance, risk and spend."
    />
  ),
});
