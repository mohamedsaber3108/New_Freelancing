import { createFileRoute } from "@tanstack/react-router";

import { CTABanner, meta } from "@/components/marketing/page-kit";
import { DiscoveryExperience } from "@/features/discovery/discovery-page";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/solutions/")({
  head: () => meta("Solutions — outcome programmes for a named problem", "Browse end-to-end solutions that start from a problem statement and end at a verified outcome, with team, timeline, budget and risk shown up front.", { path: "/solutions" }),
  component: Page,
});

function Page() {
  return (
    <PublicShell>
      <DiscoveryExperience
        mode="solutions"
        lockMode
        title="Start from the problem. End at a verified outcome."
        description="Each solution names the problem it removes, the capabilities involved, the timeline, the budget band and the delivery risk."
      />
      <CTABanner />
    </PublicShell>
  );
}
