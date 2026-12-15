import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OnRequestPage } from "@/features/enterprise/on-request";

export const Route = createFileRoute("/enterprise/scim")({
  head: () => meta("SCIM provisioning — USAM enterprise", "Create and remove user accounts from your identity provider."),
  component: () => (
    <OnRequestPage
      title="SCIM provisioning"
      description="Create and remove user accounts from your identity provider."
      topic="SCIM provisioning"
    />
  ),
});
