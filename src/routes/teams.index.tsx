import { createFileRoute } from "@tanstack/react-router";

import { CTABanner } from "@/components/marketing/page-kit";
import { listRoute } from "@/components/seo/catalog-head";
import { DiscoveryExperience } from "@/features/discovery/discovery-page";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/teams/")({
  ...listRoute("teams"),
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
