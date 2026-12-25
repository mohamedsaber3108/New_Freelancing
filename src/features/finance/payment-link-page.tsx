/** Public page for a payment link: a client without an account pays what the provider asked. */
import { useMutation, useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { Container } from "@/components/marketing/page-kit";
import { AsyncState, CardSkeleton } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Panel, Text } from "@/design-system/primitives";
import { hasHostedCheckout, openHostedCheckout } from "@/features/engagement/hosted-checkout";
import { useI18n } from "@/i18n/provider";
import { PublicShell } from "@/layouts/public-shell";
import { paymentService } from "@/services";

export function PaymentLinkPage({ token }: { token: string }) {
  const { tr } = useI18n();
  const link = useQuery({
    queryKey: ["payment-link", token],
    queryFn: () => paymentService.paymentLink(token),
  });
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [openFailed, setOpenFailed] = useState(false);
  const pay = useMutation({
    mutationFn: () =>
      paymentService.payLink(token, {
        ...(phone.trim() ? { phone: phone.trim() } : {}),
        ...(email.trim() ? { email: email.trim() } : {}),
      }),
    onSuccess: (result) => {
      if (result.checkout && hasHostedCheckout(result.checkout)) {
        openHostedCheckout(result.checkout).catch(() => setOpenFailed(true));
      }
    },
  });

  return (
    <PublicShell>
      <section className="py-10">
        <Container>
          <div className="mx-auto max-w-lg space-y-6">
            <AsyncState query={link} skeleton={<CardSkeleton rows={3} />}>
              {(data) => (
                <Panel padding="lg" className="space-y-4">
                  <Text as="h1" token="h3">
                    {tr(data.title)}
                  </Text>
                  {data.description ? (
                    <Text className="text-sm text-muted-foreground">{tr(data.description)}</Text>
                  ) : null}
                  <dl className="space-y-1 text-sm">
                    <div className="flex justify-between">
                      <dt>{tr("Requested by")}</dt>
                      <dd>{data.provider}</dd>
                    </div>
                    <div className="flex justify-between text-lg font-semibold">
                      <dt>{tr("Amount")}</dt>
                      <dd>
                        <bdi className="tabular-nums">
                          {data.amount} {data.currency}
                        </bdi>
                      </dd>
                    </div>
                  </dl>
                  {data.status !== "active" ? (
                    <p role="status" className="text-sm text-muted-foreground">
                      {data.status === "paid"
                        ? tr("This payment link has been paid.")
                        : tr("This payment link can no longer be paid.")}
                    </p>
                  ) : pay.isSuccess && !pay.data.checkout ? (
                    <p role="status" className="text-sm text-success">
                      {pay.data.status === "succeeded"
                        ? tr("Payment received. Thank you.")
                        : tr("Your payment is being confirmed.")}
                    </p>
                  ) : (
                    <form
                      className="space-y-3"
                      onSubmit={(event) => {
                        event.preventDefault();
                        pay.mutate();
                      }}
                    >
                      <div className="space-y-1">
                        <Label htmlFor="link-email">{tr("Email for your receipt")}</Label>
                        <Input
                          id="link-email"
                          type="email"
                          autoComplete="email"
                          value={email}
                          onChange={(event) => setEmail(event.target.value)}
                        />
                      </div>
                      <div className="space-y-1">
                        <Label htmlFor="link-phone">{tr("Mobile number")}</Label>
                        <Input
                          id="link-phone"
                          type="tel"
                          autoComplete="tel"
                          inputMode="tel"
                          dir="ltr"
                          value={phone}
                          onChange={(event) => setPhone(event.target.value)}
                        />
                      </div>
                      <Button className="w-full" disabled={pay.isPending}>
                        {tr("Pay")} {data.amount} {data.currency}
                      </Button>
                      {pay.isError || openFailed ? (
                        <p role="alert" className="text-sm text-destructive">
                          {tr("The payment could not start. Nothing was charged.")}
                        </p>
                      ) : null}
                    </form>
                  )}
                </Panel>
              )}
            </AsyncState>
          </div>
        </Container>
      </section>
    </PublicShell>
  );
}
