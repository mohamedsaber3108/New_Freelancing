import { createFileRoute } from "@tanstack/react-router";

import { CTABanner, meta } from "@/components/marketing/page-kit";
import { DiscoveryExperience } from "@/features/discovery/discovery-page";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/services/")({
  head: () => meta("Services — fixed-scope work with a defined outcome", "Compare productised services with packages, delivery time, verification and proof, ranked against the outcome you need.", { path: "/services" }),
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
