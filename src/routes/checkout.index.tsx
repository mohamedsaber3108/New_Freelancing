import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { FundingCheckout } from "@/features/engagement/contract-checkout";
import { JourneyPage } from "@/features/engagement/journey-kit";
import { journeyStep, useEngagementStore } from "@/stores/engagement-store";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/checkout/")({
  head: () =>
    meta(
      "Checkout — fund your project with Payment Protection",
      "Order summary, milestones, platform fee, taxes and payment protection. Funds are held in protection until you accept each milestone.",
    ),
  component: CheckoutPage,
});

function CheckoutPage() {
  const tr = useTr();
  const state = useEngagementStore();

  return (
    <JourneyPage
      step={Math.max(8, journeyStep(state))}
      eyebrow={tr("Checkout")}
      title={tr("Fund the project")}
      description={tr("Money is held with Payment Protection, not sent to the provider. It is released milestone by milestone, only after you accept the work.")}
    >
      <FundingCheckout />
    </JourneyPage>
  );
}
