import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OnRequestPage } from "@/features/enterprise/on-request";

export const Route = createFileRoute("/enterprise/sso")({
  head: () => meta("Single sign-on — USAM enterprise", "SAML and OIDC sign-in for your workforce."),
  component: () => (
    <OnRequestPage
      title="Single sign-on"
      description="SAML and OIDC sign-in for your workforce."
      topic="Single sign-on (SAML/OIDC)"
    />
  ),
});
