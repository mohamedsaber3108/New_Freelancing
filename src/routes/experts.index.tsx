import { createFileRoute } from "@tanstack/react-router";

import { CTABanner } from "@/components/marketing/page-kit";
import { listRoute } from "@/components/seo/catalog-head";
import { DiscoveryExperience } from "@/features/discovery/discovery-page";
import { PublicShell } from "@/layouts/public-shell";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/experts/")({
  ...listRoute("experts"),
  component: Page,
});

function Page() {
  const tr = useTr();
  return (
    <PublicShell>
      <DiscoveryExperience
        mode="experts"
        lockMode
        title={tr("Talk to someone who has solved this before.")}
        description={tr("A short diagnosis often reshapes the requirement, the budget and the plan before any delivery begins.")}
      />
      <CTABanner />
    </PublicShell>
  );
}
