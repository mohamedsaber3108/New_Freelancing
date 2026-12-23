import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { PaymentReturn } from "@/features/engagement/payment-return";

export const Route = createFileRoute("/checkout/return")({
  head: () =>
    meta(
      "Payment status",
      "We confirm your payment with the payment provider. The result appears here.",
    ),
  validateSearch: (search: Record<string, unknown>): { intent?: string; resultIndicator?: string } => ({
    ...(typeof search["intent"] === "string" ? { intent: search["intent"] } : {}),
    ...(typeof search["resultIndicator"] === "string"
      ? { resultIndicator: search["resultIndicator"] }
      : {}),
  }),
  component: ReturnPage,
});

function ReturnPage() {
  const { intent, resultIndicator } = Route.useSearch();
  return <PaymentReturn intentId={intent} resultIndicator={resultIndicator} />;
}
