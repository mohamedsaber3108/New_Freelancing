import { createFileRoute } from "@tanstack/react-router";

import { CTABanner } from "@/components/marketing/page-kit";
import { listRoute } from "@/components/seo/catalog-head";
import { DiscoveryExperience } from "@/features/discovery/discovery-page";
import { PublicShell } from "@/layouts/public-shell";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/teams/")({
  ...listRoute("teams"),
  component: Page,
});

function Page() {
  const tr = useTr();
  return (
    <PublicShell>
      <DiscoveryExperience
        mode="teams"
        lockMode
        title={tr("Squads that arrive complete.")}
        description={tr("Roles, capacity, availability and past work — one accountable delivery lead per team.")}
      />
      <CTABanner />
    </PublicShell>
  );
}
