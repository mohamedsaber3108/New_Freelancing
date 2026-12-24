import { createFileRoute } from "@tanstack/react-router";

import { CTABanner } from "@/components/marketing/page-kit";
import { listRoute } from "@/components/seo/catalog-head";
import { DiscoveryExperience } from "@/features/discovery/discovery-page";
import { PublicShell } from "@/layouts/public-shell";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/solutions/")({
  ...listRoute("solutions"),
  component: Page,
});

function Page() {
  const tr = useTr();
  return (
    <PublicShell>
      <DiscoveryExperience
        mode="solutions"
        lockMode
        title={tr("Start from the problem. End at a verified outcome.")}
        description={tr("Each solution names the problem it removes, the capabilities involved, the timeline, the budget band and the delivery risk.")}
      />
      <CTABanner />
    </PublicShell>
  );
}
