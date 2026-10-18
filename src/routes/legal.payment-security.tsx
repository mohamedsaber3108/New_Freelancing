import { createFileRoute } from "@tanstack/react-router";

import { LegalPage } from "@/components/marketing/legal-page";
import { meta } from "@/components/marketing/page-kit";

export const Route = createFileRoute("/legal/payment-security")({
  head: () =>
    meta(
      "Payment & card security — USAM",
      "How card payments are handled and the controls that protect your payment information.",
      { path: "/legal/payment-security" },
    ),
  component: () => <LegalPage docKey="payment-security" />,
});
