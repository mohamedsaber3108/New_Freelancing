import { createFileRoute } from "@tanstack/react-router";

import { CTABanner } from "@/components/marketing/page-kit";
import { listRoute } from "@/components/seo/catalog-head";
import { DiscoveryExperience } from "@/features/discovery/discovery-page";
import { PublicShell } from "@/layouts/public-shell";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/services/")({
  ...listRoute("services"),
  component: Page,
});

function Page() {
  const tr = useTr();
  return (
    <PublicShell>
      <DiscoveryExperience
        mode="services"
        lockMode
        title={tr("Fixed scope. Fixed price. Defined outcome.")}
        description={tr("Every service carries packages, delivery time and verified proof of past work so you can commit with confidence.")}
      />
      <CTABanner />
    </PublicShell>
  );
}
