import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OnRequestPage } from "@/features/enterprise/on-request";

export const Route = createFileRoute("/enterprise/workforce")({
  head: () => meta("Workforce — USAM enterprise", "One register for internal talent, freelancers and vendors."),
  component: () => (
    <OnRequestPage
      title="Workforce"
      description="One register for internal talent, freelancers and vendors."
      topic="Workforce register"
    />
  ),
});
