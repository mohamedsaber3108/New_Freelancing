import { createFileRoute } from "@tanstack/react-router";

import { CTABanner } from "@/components/marketing/page-kit";
import { listRoute } from "@/components/seo/catalog-head";
import { DiscoveryExperience } from "@/features/discovery/discovery-page";
import { PublicShell } from "@/layouts/public-shell";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/talent/")({
  ...listRoute("talent"),
  component: Page,
});

function Page() {
  const tr = useTr();
  return (
    <PublicShell>
      <DiscoveryExperience
        mode="talent"
        lockMode
        title={tr("People matched to the problem, not to keywords.")}
        description={tr("Freelancers, specialists, experts and consultants — ranked by evidence of delivered outcomes, availability and budget fit.")}
      />
      <CTABanner />
    </PublicShell>
  );
}
