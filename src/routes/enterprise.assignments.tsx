import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OnRequestPage } from "@/features/enterprise/on-request";

export const Route = createFileRoute("/enterprise/assignments")({
  head: () =>
    meta(
      "Assignments — USAM workforce OS",
      "Who is assigned where, for how long, at what cost.",
    ),
  component: () => (
    <OnRequestPage
      title="Assignments"
      description="Who is assigned where, for how long, at what cost."
      topic="Assignments"
    />
  ),
});