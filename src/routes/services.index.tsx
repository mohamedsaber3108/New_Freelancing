import { createFileRoute } from "@tanstack/react-router";

import { CTABanner } from "@/components/marketing/page-kit";
import { listRoute } from "@/components/seo/catalog-head";
import { DiscoveryExperience } from "@/features/discovery/discovery-page";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/services/")({
  ...listRoute("services"),
  component: Page,
});

function Page() {
  return (
    <PublicShell>
      <DiscoveryExperience
        mode="services"
        lockMode
        title="Fixed scope. Fixed price. Defined outcome."
        description="Every service carries packages, delivery time and verified proof of past work so you can commit with confidence."
      />
      <CTABanner />
    </PublicShell>
  );
}
