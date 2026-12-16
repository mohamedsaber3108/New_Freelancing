import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OnRequestPage } from "@/features/enterprise/on-request";

export const Route = createFileRoute("/enterprise/settings")({
  head: () =>
    meta(
      "Enterprise settings — USAM workforce OS",
      "Workspace, security, data residency and policy.",
    ),
  component: () => (
    <OnRequestPage
      title="Enterprise settings"
      description="Workspace, security, data residency and policy."
      topic="Enterprise settings"
    />
  ),
});