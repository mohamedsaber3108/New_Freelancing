import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { FundingSuccess } from "@/features/engagement/contract-checkout";
import { JourneyPage } from "@/features/engagement/journey-kit";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/checkout/success")({
  head: () =>
    meta(
      "Project funded — kickoff details and next steps",
      "Your project is created and funded. See the project ID, provider, timeline, first milestone and what happens next.",
    ),
  component: SuccessPage,
});

function SuccessPage() {
  const tr = useTr();
  return (
    <JourneyPage
      step={9}
      eyebrow={tr("Success")}
      title={tr("You're funded and ready to start")}
      description={tr("Payment Protection is live, the provider is notified and the workspace is open.")}
    >
      <FundingSuccess />
    </JourneyPage>
  );
}
