import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OnRequestPage } from "@/features/enterprise/on-request";

export const Route = createFileRoute("/enterprise/compliance")({
  head: () => meta("Compliance — USAM enterprise", "Compliance reviews and documents for your workforce."),
  component: () => (
    <OnRequestPage
      title="Compliance"
      description="Compliance reviews and documents for your workforce."
      topic="Compliance"
    />
  ),
});
