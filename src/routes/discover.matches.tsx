import { Link, createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { Button } from "@/components/ui/button";
import { JourneyPage, StepGate } from "@/features/engagement/journey-kit";
import { MatchResults } from "@/features/engagement/matching";
import { journeyStep, useEngagementStore } from "@/stores/engagement-store";

export const Route = createFileRoute("/discover/matches")({
  head: () =>
    meta(
      "Matched providers — ranked with evidence, outcomes and risk",
      "See who fits your scope and why, with proof of work, outcome history, availability, budget fit and risk shown for every match.",
    ),
  component: MatchesPage,
});

function MatchesPage() {
  const state = useEngagementStore();

  return (
    <JourneyPage
      step={Math.max(4, journeyStep(state))}
      eyebrow="Matching"
      title="Who should deliver this"
      description="Ranked against your approved solution design. Every score is explained by evidence, not a black box."
      action={
        state.shortlist.length ? (
          <Button asChild variant="outline">
            <Link to="/discover/shortlist">Shortlist ({state.shortlist.length})</Link>
          </Button>
        ) : undefined
      }
    >
      {state.blueprint ? (
        <MatchResults />
      ) : (
        <StepGate
          title="Approve a solution design first"
          body="Matching ranks providers against the scope, timeline and budget in your approved design."
          to="/discover"
          cta="Back to discovery"
        />
      )}
    </JourneyPage>
  );
}
