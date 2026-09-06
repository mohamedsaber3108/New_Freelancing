import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import {
  BriefConfirmation,
  DiscoveryIntake,
  SolutionArchitect,
  SolutionRouter,
} from "@/features/engagement/discovery-flow";
import { JourneyPage } from "@/features/engagement/journey-kit";
import { journeyStep, useEngagementStore } from "@/stores/engagement-store";

export const Route = createFileRoute("/discover/")({
  head: () =>
    meta(
      "AI discovery — turn a problem into a scoped, priced engagement",
      "Describe the outcome you need. Our AI extracts the goal, scope, budget and risks, then routes you to the right way of getting it done.",
    ),
  component: DiscoverPage,
});

function DiscoverPage() {
  const state = useEngagementStore();
  const step = journeyStep(state);

  return (
    <JourneyPage
      step={step}
      eyebrow="AI discovery"
      title="Tell us what you need to get done."
      description="No job post, no category picking. Describe the problem and we work out the scope, the price and the right kind of provider."
    >
      <div className="space-y-10">
        <DiscoveryIntake />
        {state.brief ? <BriefConfirmation /> : null}
        {state.briefConfirmed ? <SolutionRouter /> : null}
        {state.path ? <SolutionArchitect /> : null}
      </div>
    </JourneyPage>
  );
}
