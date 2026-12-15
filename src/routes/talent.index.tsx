import { createFileRoute } from "@tanstack/react-router";

import { CTABanner, meta } from "@/components/marketing/page-kit";
import { DiscoveryExperience } from "@/features/discovery/discovery-page";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/talent/")({
  head: () => meta("Talent — freelancers, specialists and experts, matched to your problem", "Browse verified independent professionals matched on the problem you need solved, with explained reasoning and proof of past outcomes.", { path: "/talent" }),
  component: Page,
});

function Page() {
  return (
    <PublicShell>
      <DiscoveryExperience
        mode="talent"
        lockMode
        title="People matched to the problem, not to keywords."
        description="Freelancers, specialists, experts and consultants — ranked by evidence of delivered outcomes, availability and budget fit."
      />
      <CTABanner />
    </PublicShell>
  );
}
