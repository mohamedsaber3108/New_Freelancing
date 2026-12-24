import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { ProposalAndQuote } from "@/features/engagement/deal";
import { JourneyPage } from "@/features/engagement/journey-kit";
import { journeyStep, useEngagementStore } from "@/stores/engagement-store";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/discover/proposal")({
  head: () =>
    meta(
      "Proposal and dynamic quote — scope, price and assumptions",
      "AI drafts scope, approach, timeline, assumptions, exclusions and risks, then builds a custom quote when no package fits.",
    ),
  component: ProposalPage,
});

function ProposalPage() {
  const tr = useTr();
  const state = useEngagementStore();

  return (
    <JourneyPage
      step={Math.max(6, journeyStep(state))}
      eyebrow={tr("Proposal")}
      title={tr("Scope, price and what's excluded")}
      description={tr("A draft both sides can edit. Nothing here is binding — the contract comes after you agree the terms.")}
    >
      <ProposalAndQuote />
    </JourneyPage>
  );
}
