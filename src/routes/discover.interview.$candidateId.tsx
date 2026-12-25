import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OfferInterviewForm } from "@/features/buying/interviews-page";
import { InterviewWorkspace } from "@/features/engagement/interview";
import { JourneyPage } from "@/features/engagement/journey-kit";
import { journeyStep, useEngagementStore } from "@/stores/engagement-store";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/discover/interview/$candidateId")({
  head: () =>
    meta(
      "Interview — AI questions, scorecard and decision",
      "Run a structured interview with AI-generated questions, evidence prompts, a weighted scorecard and a recorded decision.",
    ),
  component: InterviewPage,
});

function InterviewPage() {
  const tr = useTr();
  const { candidateId } = Route.useParams();
  const state = useEngagementStore();

  return (
    <JourneyPage
      step={Math.max(5, journeyStep(state))}
      eyebrow={tr("Interview")}
      title={tr("Structured interview")}
      description={tr("Questions generated from your brief, scored against weighted criteria so the decision is defensible.")}
    >
      <InterviewWorkspace candidateId={candidateId} />
      <OfferInterviewForm providerId={candidateId} />
    </JourneyPage>
  );
}
