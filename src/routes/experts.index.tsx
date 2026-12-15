import { createFileRoute } from "@tanstack/react-router";

import { CTABanner, meta } from "@/components/marketing/page-kit";
import { DiscoveryExperience } from "@/features/discovery/discovery-page";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/experts/")({
  head: () => meta("Experts — diagnosis and second opinions on demand", "Book specialists for consultations and diagnosis, with specialty, experience, consultation rate, availability and rating shown before you book.", { path: "/experts" }),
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
