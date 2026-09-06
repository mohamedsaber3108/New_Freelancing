import { createFileRoute } from "@tanstack/react-router";

import { CatalogSection } from "@/components/marketing/catalog-section";
import { CTABanner, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { SolutionCard } from "@/components/marketplace/cards";
import { useSolutions } from "@/hooks/use-platform-data";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/solutions")({
  head: () => meta("Solutions — outcome-based delivery programs", "Outcome-based solutions with defined scope, assembled squads and verified delivery."),
  component: SolutionsPage,
});

function SolutionsPage() {
  const query = useSolutions();
  return (
    <PublicShell>
      <PageHero
        eyebrow="Outcome solutions"
        title="Buy the outcome, not the hours."
        body="MVP launch, e-commerce launch, AI customer support, marketing growth, data analytics and automation — each with a defined outcome and verification step."
        primary={{ label: "Describe your problem", to: "/explore" }}
        secondary={{ label: "How it works", to: "/how-it-works" }}
      />
      <Section>
        <SectionIntro title="Outcome solutions" body="Scope, squad, milestones and verification bundled into one program." />
        <div className="mt-8">
          <CatalogSection query={query} keyOf={(item) => item.id} render={(item) => <SolutionCard solution={item} />} />
        </div>
      </Section>
      <CTABanner />
    </PublicShell>
  );
}
