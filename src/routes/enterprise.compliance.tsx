import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/enterprise/compliance")({
  head: () => meta("Compliance — Ovria workforce OS", "Verification, documents, expiry, country, classification and audit."),
  component: () => (
    <OrgSectionPage
      persona="enterprise"
      sectionKey="compliance"
      title="Compliance"
      description="Verification, documents, expiry, country, classification and audit."
    />
  ),
});
