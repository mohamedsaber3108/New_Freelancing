import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OnRequestPage } from "@/features/enterprise/on-request";

export const Route = createFileRoute("/enterprise/vendors")({
  head: () =>
    meta(
      "Vendor management — USAM workforce OS",
      "Profiles, contracts, projects, performance, risk, spend and compliance.",
    ),
  component: () => (
    <OnRequestPage
      title="Vendor management"
      description="Profiles, contracts, projects, performance, risk, spend and compliance."
      topic="Vendor management"
    />
  ),
});