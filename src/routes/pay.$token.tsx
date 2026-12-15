import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { PaymentLinkPage } from "@/features/finance/payment-link-page";

export const Route = createFileRoute("/pay/$token")({
  head: () => meta("Pay", "Pay a payment request from a USAM provider."),
  component: PayPage,
});

function PayPage() {
  const { token } = Route.useParams();
  return <PaymentLinkPage token={token} />;
}
