/** Where the payment provider sends the buyer back. It shows only what our own status endpoint
 * says. The provider's `resultIndicator` is handed to the server, which checks it and asks the
 * gateway; the page never trusts the query string, so a forged address cannot show a paid state. */
import { Link } from "@tanstack/react-router";
import { AlertTriangle, CheckCircle2, Loader2 } from "lucide-react";
import { useEffect, useRef } from "react";

import { Container } from "@/components/marketing/page-kit";
import { Button } from "@/components/ui/button";
import { Panel, Text } from "@/design-system/primitives";
import { useConfirmPayment, usePaymentStatus } from "@/hooks/use-platform-data";
import { useI18n } from "@/i18n/provider";
import { PublicShell } from "@/layouts/public-shell";

import { paymentReturnView } from "./payment-state";

export function PaymentReturn({
  intentId,
  resultIndicator,
}: {
  intentId: string | undefined;
  /** MPGS adds this to the return address. It is only passed on to the server, which checks it
   * and asks the gateway; this page still shows nothing but the status our server reports. */
  resultIndicator?: string | undefined;
}) {
  const { tr } = useI18n();
  const confirm = useConfirmPayment();
  const sent = useRef(false);
  useEffect(() => {
    if (!intentId || !resultIndicator || sent.current) return;
    sent.current = true;
    confirm.mutate({ intentId, resultIndicator });
    // eslint-disable-next-line react-hooks/exhaustive-deps -- send once per page load
  }, [intentId, resultIndicator]);
  const status = usePaymentStatus(intentId);
  const view = paymentReturnView(intentId, status.isError, status.data?.status);

  let body;
  if (view === "none") {
    body = (
      <Panel variant="outline" padding="lg" className="space-y-2 text-center">
        <Text as="h2" token="h4">
          {tr("No payment to show")}
        </Text>
        <Text className="text-sm text-muted-foreground">
          {tr("Open this page from the payment you just made, or check your projects.")}
        </Text>
      </Panel>
    );
  } else if (view === "error") {
    body = (
      <Panel variant="outline" padding="lg" className="space-y-3 text-center" role="alert">
        <AlertTriangle className="mx-auto size-6 text-warning" aria-hidden />
        <Text as="h2" token="h4">
          {tr("We could not check your payment")}
        </Text>
        <Text className="text-sm text-muted-foreground">
          {tr("Your payment is safe. Try again in a moment.")}
        </Text>
        <Button onClick={() => void status.refetch()}>{tr("Try again")}</Button>
      </Panel>
    );
  } else if (view === "succeeded") {
    body = (
      <Panel variant="outline" padding="lg" className="space-y-3 text-center" role="status">
        <CheckCircle2 className="mx-auto size-6 text-success" aria-hidden />
        <Text as="h2" token="h4">
          {tr("Payment received")}
        </Text>
        <Text className="text-sm text-muted-foreground">
          {tr("The money is held in escrow until you accept the work.")}
        </Text>
        <Button asChild>
          <Link to="/client/projects">{tr("Go to my projects")}</Link>
        </Button>
      </Panel>
    );
  } else if (view === "failed") {
    body = (
      <Panel variant="outline" padding="lg" className="space-y-3 text-center" role="alert">
        <AlertTriangle className="mx-auto size-6 text-destructive" aria-hidden />
        <Text as="h2" token="h4">
          {tr("The payment did not go through")}
        </Text>
        <Text className="text-sm text-muted-foreground">
          {tr("Nothing was taken, or it was returned. You can try again.")}
        </Text>
        <Button asChild>
          <Link to="/checkout">{tr("Back to checkout")}</Link>
        </Button>
      </Panel>
    );
  } else if (view === "review") {
    body = (
      <Panel variant="outline" padding="lg" className="space-y-2 text-center" role="status">
        <AlertTriangle className="mx-auto size-6 text-warning" aria-hidden />
        <Text as="h2" token="h4">
          {tr("We are checking your payment")}
        </Text>
        <Text className="text-sm text-muted-foreground">
          {tr("Our team is reviewing it. You do not need to pay again.")}
        </Text>
      </Panel>
    );
  } else {
    body = (
      <Panel variant="outline" padding="lg" className="space-y-2 text-center" role="status">
        <Loader2 className="mx-auto size-6 animate-spin motion-reduce:animate-none" aria-hidden />
        <Text as="h2" token="h4">
          {tr("Confirming your payment")}
        </Text>
        <Text className="text-sm text-muted-foreground">
          {tr("This usually takes a few seconds. Keep this page open.")}
        </Text>
      </Panel>
    );
  }

  return (
    <PublicShell>
      <section className="py-10">
        <Container>
          <div className="mx-auto max-w-lg space-y-6">{body}</div>
        </Container>
      </section>
    </PublicShell>
  );
}
