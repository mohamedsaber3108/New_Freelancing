import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OnRequestPage } from "@/features/enterprise/on-request";

export const Route = createFileRoute("/enterprise/analytics")({
  head: () =>
    meta(
      "Workforce analytics — USAM workforce OS",
      "Time to hire, project success, provider performance, outcomes and savings.",
    ),
  component: () => (
    <OnRequestPage
      title="Workforce analytics"
      description="Time to hire, project success, provider performance, outcomes and savings."
      topic="Workforce analytics"
    />
  ),
});