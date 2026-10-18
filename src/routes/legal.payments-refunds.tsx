import { createFileRoute } from "@tanstack/react-router";

import { LegalPage } from "@/components/marketing/legal-page";
import { meta } from "@/components/marketing/page-kit";

export const Route = createFileRoute("/legal/payments-refunds")({
  head: () =>
    meta(
      "Payment, refund & cancellation terms — USAM",
      "How payments, fees, refunds and cancellations work.",
      { path: "/legal/payments-refunds" },
    ),
  component: () => <LegalPage docKey="payments-refunds" />,
});
