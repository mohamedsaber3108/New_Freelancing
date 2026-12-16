import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OnRequestPage } from "@/features/enterprise/on-request";

export const Route = createFileRoute("/enterprise/requests")({
  head: () =>
    meta(
      "Requests — USAM workforce OS",
      "Demand across business units, with approval and sourcing route.",
    ),
  component: () => (
    <OnRequestPage
      title="Requests"
      description="Demand across business units, with approval and sourcing route."
      topic="Enterprise requests"
    />
  ),
});