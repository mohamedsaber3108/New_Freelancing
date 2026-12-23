/** Contract review, funding checkout and the created-project success state. */
import { MoneyAmount } from "@/design-system/money-amount";
import { Link, useNavigate } from "@tanstack/react-router";
import { CheckCircle2, Lock, ShieldCheck } from "lucide-react";
import { useState } from "react";

import { Panel, SectionHeading, Text } from "@/design-system/primitives";
import { PaymentTermsNotice } from "@/components/legal/point-of-action-notices";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { useCreateCheckout, useFundProject } from "@/hooks/use-platform-data";
import { useRequireLogin } from "@/hooks/use-require-login";
import { useI18n } from "@/i18n/provider";
import { useEngagementStore } from "@/stores/engagement-store";

import { hasHostedCheckout, openHostedCheckout } from "./hosted-checkout";
import { Bullets, ConfirmAction, KeyValue, StepGate, money } from "./journey-kit";

export function ContractReview() {
  const navigate = useNavigate();
  const { contract, quote, contractAccepted, acceptContract, setCheckout } = useEngagementStore();
  const createCheckout = useCreateCheckout();
  const requireLogin = useRequireLogin();

  if (!contract || !quote)
    return (
      <StepGate
        title="No contract yet"
        body="Agree the commercial terms first and we will draft the contract for review."
        to="/discover/proposal"
        cta="Back to proposal"
      />
    );

  const clauses = [
    { label: "Payment", value: contract.payment },
    { label: "Intellectual property", value: contract.ip },
    { label: "Confidentiality", value: contract.confidentiality },
    { label: "Cancellation", value: contract.cancellation },
    { label: "Acceptance", value: contract.acceptance },
    { label: "Change policy", value: contract.changePolicy },
  ];

  const proceed = () => {
    if (!requireLogin()) return;
    acceptContract(true);
    createCheckout.mutate(
      { contract, quote },
      {
        onSuccess: (summary) => {
          setCheckout(summary);
          void navigate({ to: "/checkout" });
        },
      },
    );
  };

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
      <Panel padding="lg" className="space-y-6">
        <SectionHeading
          eyebrow={`Contract ${contract.reference}`}
          title={contract.engagement}
          description={`Between you and ${contract.providerName}. Review every clause — nothing is binding until you accept it here.`}
          action={<Badge variant="secondary">Unsigned</Badge>}
        />
        <div>
          <Text token="label">Scope</Text>
          <Bullets items={contract.scope} tone="positive" />
        </div>
        <div>
          <Text token="label">Deliverables</Text>
          <Bullets items={contract.deliverables} tone="positive" />
        </div>
        <div>
          <Text token="label">Milestones and payment schedule</Text>
          <ul className="mt-1 space-y-2">
            {contract.milestones.map((milestone) => (
              <li key={milestone.name} className="rounded-lg border border-border p-3 text-sm">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-medium">{milestone.name}</span>
                  <span>
                    <MoneyAmount amount={milestone.amount} currency={contract.currency} maximumFractionDigits={0} /> · {milestone.due}
                  </span>
                </div>
                <p className="mt-1 text-xs text-muted-foreground">{milestone.acceptance}</p>
              </li>
            ))}
          </ul>
        </div>
        <dl className="grid gap-4 sm:grid-cols-2">
          {clauses.map((clause) => (
            <div key={clause.label}>
              <dt className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
                {clause.label}
              </dt>
              <dd className="text-sm text-muted-foreground">{clause.value}</dd>
            </div>
          ))}
        </dl>
      </Panel>

      <div className="space-y-4">
        <Panel padding="lg" className="space-y-3">
          <KeyValue label="Provider" value={contract.providerName} />
          <KeyValue label="Timeline" value={contract.timeline} />
          <KeyValue label="Contract value" value={<MoneyAmount amount={contract.total} currency={contract.currency} maximumFractionDigits={0} />} />
          <p className="text-xs text-muted-foreground">
            Accepting the contract does not move money. Funding is a separate, explicit step.
          </p>
          <ConfirmAction
            trigger={
              <Button className="w-full" disabled={createCheckout.isPending}>
                {contractAccepted ? "Continue to funding" : "Accept contract"}
              </Button>
            }
            title="Accept this contract?"
            description="You are agreeing to the scope, milestones, payment schedule, IP and cancellation terms above."
            details={[
              { label: "Contract", value: contract.reference },
              { label: "Provider", value: contract.providerName },
              { label: "Value", value: <MoneyAmount amount={contract.total} currency={contract.currency} maximumFractionDigits={0} /> },
              { label: "Timeline", value: contract.timeline },
            ]}
            acknowledgement="I have read the contract and agree to its terms on behalf of my organisation."
            confirmLabel="Accept contract"
            pending={createCheckout.isPending}
            error={createCheckout.isError ? "We could not open checkout. Try again." : null}
            onConfirm={proceed}
          />
        </Panel>
      </div>
    </div>
  );
}

export function FundingCheckout() {
  const navigate = useNavigate();
  const { checkout, contract, setFunding } = useEngagementStore();
  const fund = useFundProject();
  const requireLogin = useRequireLogin();
  const { tr } = useI18n();
  const [method, setMethod] = useState("card");
  const [confirming, setConfirming] = useState(false);
  const [phone, setPhone] = useState("");
  const [openFailed, setOpenFailed] = useState(false);

  if (!checkout || !contract)
    return (
      <StepGate
        title="Nothing to fund yet"
        body="Accept a contract and we will prepare the order summary and payment protection terms."
        to="/discover/contract"
        cta="Review contract"
      />
    );

  const submit = () => {
    if (!requireLogin()) return;
    fund.mutate(
      {
        checkoutId: checkout.id,
        method,
        providerName: checkout.providerName,
        engagement: checkout.engagement,
        amount: checkout.total,
        currency: checkout.currency,
        ...(phone.trim() ? { phone: phone.trim() } : {}),
      },
      {
        onSuccess: (result) => {
          // A payment provider takes the buyer to its own hosted page. We never see card data.
          if (result.status === "processing" && result.checkout && hasHostedCheckout(result.checkout)) {
            setOpenFailed(false);
            openHostedCheckout(result.checkout).catch(() => setOpenFailed(true));
            return;
          }
          // The server answers "processing" while the provider has not confirmed the payment.
          // Nothing is funded yet, so stay here instead of showing a funded project.
          if (result.status === "processing") {
            setConfirming(true);
            return;
          }
          setFunding(result);
          void navigate({ to: "/checkout/success" });
        },
      },
    );
  };

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_360px]">
      <div className="space-y-4">
        <Panel padding="lg" className="space-y-4">
          <Text token="label">Order summary</Text>
          <div className="grid gap-4 sm:grid-cols-2">
            <KeyValue label="Provider" value={checkout.providerName} />
            <KeyValue label="Engagement" value={checkout.engagement} />
            <KeyValue label="Scope" value={checkout.scopeSummary} />
            <KeyValue label="Contract" value={contract.reference} />
          </div>
          <div>
            <Text token="label">Milestones funded</Text>
            <ul className="mt-1 space-y-2 text-sm">
              {checkout.milestones.map((milestone) => (
                <li key={milestone.name} className="flex items-center justify-between gap-3">
                  <span>
                    {milestone.name} <span className="text-muted-foreground">· {milestone.due}</span>
                  </span>
                  <span className="font-medium"><MoneyAmount amount={milestone.amount} currency={checkout.currency} maximumFractionDigits={0} /></span>
                </li>
              ))}
            </ul>
          </div>
        </Panel>

        <Panel padding="lg" className="space-y-3">
          <Text token="label">Payment method</Text>
          <RadioGroup value={method} onValueChange={setMethod} className="space-y-2">
            {checkout.fundingMethods.map((option) => (
              <Label
                key={option.id}
                htmlFor={option.id}
                className="flex cursor-pointer items-start gap-3 rounded-lg border border-border p-3"
              >
                <RadioGroupItem id={option.id} value={option.id} className="mt-0.5" />
                <span>
                  <span className="font-medium">{option.label}</span>
                  <span className="block text-xs text-muted-foreground">{option.detail}</span>
                </span>
              </Label>
            ))}
          </RadioGroup>
          <div className="space-y-1 pt-2">
            <Label htmlFor="pay-phone">{tr("Mobile number")}</Label>
            <Input
              id="pay-phone"
              type="tel"
              autoComplete="tel"
              inputMode="tel"
              dir="ltr"
              value={phone}
              onChange={(event) => setPhone(event.target.value)}
            />
            <p className="text-xs text-muted-foreground">
              {tr("Needed by the payment provider when you pay by card or wallet.")}
            </p>
          </div>
        </Panel>

        <Panel padding="lg" variant="muted" className="space-y-3">
          <div className="flex items-center gap-2">
            <ShieldCheck className="size-4 text-success" aria-hidden />
            <Text token="label">Payment protection</Text>
          </div>
          <Bullets items={checkout.paymentProtection} tone="positive" />
          <p className="text-xs text-muted-foreground">{checkout.refundPolicy}</p>
        </Panel>
      </div>

      <Panel padding="lg" variant="brand" className="h-fit space-y-3">
        <Text token="label">Total to fund</Text>
        <dl className="space-y-2 text-sm">
          <div className="flex justify-between">
            <dt className="text-muted-foreground">Subtotal</dt>
            <dd><MoneyAmount amount={checkout.subtotal} currency={checkout.currency} maximumFractionDigits={0} /></dd>
          </div>
          <div className="flex justify-between">
            <dt className="text-muted-foreground">Platform fee</dt>
            <dd><MoneyAmount amount={checkout.platformFee} currency={checkout.currency} maximumFractionDigits={0} /></dd>
          </div>
          <div className="flex justify-between">
            <dt className="text-muted-foreground">Taxes</dt>
            <dd><MoneyAmount amount={checkout.taxes} currency={checkout.currency} maximumFractionDigits={0} /></dd>
          </div>
        </dl>
        <div className="flex items-center justify-between border-t border-border pt-3 text-lg font-semibold">
          <span>Total</span>
          <span>
            <MoneyAmount
              amount={checkout.total}
              currency={checkout.currency}
              maximumFractionDigits={0}
              breakdown={[
                { label: tr("Subtotal"), amount: checkout.subtotal },
                { label: tr("Platform fee"), amount: checkout.platformFee },
                { label: tr("Taxes"), amount: checkout.taxes },
              ]}
            />
          </span>
        </div>
        <ConfirmAction
          trigger={
            <Button className="w-full" disabled={fund.isPending}>
              <Lock className="size-4" aria-hidden /> Fund project
            </Button>
          }
          title="Fund this project?"
          description="Funds move into escrow now. They are released to the provider only as you accept each milestone."
          details={[
            { label: "Provider", value: checkout.providerName },
            { label: "Contract", value: contract.reference },
            { label: "Amount held in escrow", value: <MoneyAmount amount={checkout.total} currency={checkout.currency} maximumFractionDigits={0} /> },
            { label: "Payment method", value: method },
          ]}
          acknowledgement="I authorise this payment into escrow and understand the refund policy."
          confirmLabel={`Fund ${money(checkout.total, checkout.currency)}`}
          pending={fund.isPending}
          error={fund.isError ? "The payment could not be authorised. No funds were taken." : null}
          onConfirm={submit}
        />
        {openFailed && (
          <p role="alert" className="text-sm text-destructive">
            {tr("We could not open the payment page. Nothing was charged. Try again.")}
          </p>
        )}
        {confirming && (
          <p role="status" className="text-sm text-muted-foreground">
            Your payment is being confirmed. The project is funded once it clears.
          </p>
        )}
        <p className="text-xs text-muted-foreground">
          You will see a final confirmation before anything is charged.
        </p>
        <PaymentTermsNotice className="pt-1" />
      </Panel>
    </div>
  );
}

export function FundingSuccess() {
  const { funding, reset } = useEngagementStore();

  if (!funding)
    return (
      <StepGate
        title="No funded project yet"
        body="Once a project is funded, its confirmation and next steps appear here."
        to="/discover"
        cta="Start a new brief"
      />
    );

  return (
    <Panel padding="lg" className="mx-auto max-w-2xl space-y-6 text-center">
      <CheckCircle2 className="mx-auto size-10 text-success" aria-hidden />
      <div className="space-y-2">
        <Text as="h2" token="h3">
          Project created and funded
        </Text>
        <Text className="text-sm text-muted-foreground">
          {funding.providerName} has been notified. Funds are held in escrow until you accept the first
          milestone.
        </Text>
      </div>
      <dl className="grid gap-4 text-start sm:grid-cols-2">
        <KeyValue label="Project ID" value={funding.projectId} />
        <KeyValue label="Payment reference" value={funding.reference} />
        <KeyValue label="Provider" value={funding.providerName} />
        <KeyValue label="Engagement" value={funding.engagement} />
        <KeyValue label="Funded" value={<MoneyAmount amount={funding.fundedAmount} currency={funding.currency} maximumFractionDigits={0} />} />
        <KeyValue label="Kickoff" value={new Date(funding.startDate).toLocaleDateString()} />
        <KeyValue label="First milestone" value={funding.firstMilestone} />
        <KeyValue label="Next step" value={funding.nextStep} />
      </dl>
      <div className="flex flex-wrap justify-center gap-3">
        <Button asChild>
          <Link to="/client/projects/$id" params={{ id: funding.projectId }}>
            Open the project workspace
          </Link>
        </Button>
        <Button variant="outline" asChild onClick={() => reset()}>
          <Link to="/discover">Start another brief</Link>
        </Button>
      </div>
    </Panel>
  );
}
