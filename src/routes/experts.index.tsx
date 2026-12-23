import { createFileRoute } from "@tanstack/react-router";

import { CTABanner } from "@/components/marketing/page-kit";
import { listRoute } from "@/components/seo/catalog-head";
import { DiscoveryExperience } from "@/features/discovery/discovery-page";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/experts/")({
  ...listRoute("experts"),
  component: Page,
});

function Page() {
  return (
    <PublicShell>
      <DiscoveryExperience
        mode="experts"
        lockMode
        title="Talk to someone who has solved this before."
        description="A short diagnosis often reshapes the requirement, the budget and the plan before any delivery begins."
      />
      <CTABanner />
    </PublicShell>
  );
}
