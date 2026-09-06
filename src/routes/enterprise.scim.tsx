import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/enterprise/scim")({
  head: () => meta("SCIM provisioning — Ovria workforce OS", "Automatic user and group lifecycle from your identity provider."),
  component: () => (
    <OrgSectionPage
      persona="enterprise"
      sectionKey="scim"
      title="SCIM provisioning"
      description="Automatic user and group lifecycle from your identity provider."
    />
  ),
});
