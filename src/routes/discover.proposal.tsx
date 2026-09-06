import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { ProposalAndQuote } from "@/features/engagement/deal";
import { JourneyPage } from "@/features/engagement/journey-kit";
import { journeyStep, useEngagementStore } from "@/stores/engagement-store";

export const Route = createFileRoute("/discover/proposal")({
  head: () =>
    meta(
      "Proposal and dynamic quote — scope, price and assumptions",
      "AI drafts scope, approach, timeline, assumptions, exclusions and risks, then builds a custom quote when no package fits.",
    ),
  component: ProposalPage,
});

function ProposalPage() {
  const state = useEngagementStore();

  return (
    <JourneyPage
      step={Math.max(6, journeyStep(state))}
      eyebrow="Proposal"
      title="Scope, price and what's excluded"
      description="A draft both sides can edit. Nothing here is binding — the contract comes after you agree the terms."
    >
      <ProposalAndQuote />
    </JourneyPage>
  );
}
