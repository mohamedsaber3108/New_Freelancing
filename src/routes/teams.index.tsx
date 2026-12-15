import { createFileRoute } from "@tanstack/react-router";

import { CTABanner, meta } from "@/components/marketing/page-kit";
import { DiscoveryExperience } from "@/features/discovery/discovery-page";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/teams/")({
  head: () => meta("Teams — assembled squads with one accountable lead", "Find delivery squads with roles, capacity, availability, skills and past work, matched to the outcome you need.", { path: "/teams" }),
  component: Page,
});

function Page() {
  return (
    <PublicShell>
      <DiscoveryExperience
        mode="teams"
        lockMode
        title="Squads that arrive complete."
        description="Roles, capacity, availability and past work — one accountable delivery lead per team."
      />
      <CTABanner />
    </PublicShell>
  );
}
