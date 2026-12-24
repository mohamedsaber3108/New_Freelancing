import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { NegotiationThread } from "@/features/engagement/deal";
import { JourneyPage } from "@/features/engagement/journey-kit";
import { journeyStep, useEngagementStore } from "@/stores/engagement-store";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/discover/negotiation")({
  head: () =>
    meta(
      "Negotiation — track offers, counters and acceptance",
      "Every offer, counteroffer, acceptance, rejection and expiry tracked in one thread so the agreed terms are never ambiguous.",
    ),
  component: NegotiationPage,
});

function NegotiationPage() {
  const tr = useTr();
  const state = useEngagementStore();

  return (
    <JourneyPage
      step={Math.max(6, journeyStep(state))}
      eyebrow={tr("Negotiation")}
      title={tr("Agree the terms")}
      description={tr("Offers and counters are tracked with amounts, timelines and expiry. Accepting generates the contract for review.")}
    >
      <NegotiationThread />
    </JourneyPage>
  );
}
