import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { ContractReview } from "@/features/engagement/contract-checkout";
import { JourneyPage } from "@/features/engagement/journey-kit";
import { journeyStep, useEngagementStore } from "@/stores/engagement-store";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/discover/contract")({
  head: () =>
    meta(
      "Contract review — scope, milestones, IP and cancellation",
      "Review the full contract summary: scope, deliverables, milestones, payment schedule, IP, confidentiality, cancellation and change policy.",
    ),
  component: ContractPage,
});

function ContractPage() {
  const tr = useTr();
  const state = useEngagementStore();

  return (
    <JourneyPage
      step={Math.max(7, journeyStep(state))}
      eyebrow={tr("Contract")}
      title={tr("Review before you sign")}
      description={tr("Read every clause. Accepting the contract is an explicit step, and it still does not move any money.")}
    >
      <ContractReview />
    </JourneyPage>
  );
}
