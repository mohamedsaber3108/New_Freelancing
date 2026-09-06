import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/enterprise/vendors")({
  head: () => meta("Vendor management — Ovria workforce OS", "Profiles, contracts, projects, performance, risk, spend and compliance."),
  component: () => (
    <OrgSectionPage
      persona="enterprise"
      sectionKey="vendors"
      title="Vendor management"
      description="Profiles, contracts, projects, performance, risk, spend and compliance."
    />
  ),
});
