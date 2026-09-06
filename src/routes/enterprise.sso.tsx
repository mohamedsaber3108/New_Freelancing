import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/enterprise/sso")({
  head: () => meta("Single sign-on — Ovria workforce OS", "SAML and OIDC configuration for workforce access."),
  component: () => (
    <OrgSectionPage
      persona="enterprise"
      sectionKey="sso"
      title="Single sign-on"
      description="SAML and OIDC configuration for workforce access."
    />
  ),
});
