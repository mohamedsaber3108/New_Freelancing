import { createFileRoute } from "@tanstack/react-router";

import { CatalogSection } from "@/components/marketing/catalog-section";
import { CTABanner, FeatureGrid, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { TalentCard } from "@/components/marketplace/cards";
import { useTalent } from "@/hooks/use-platform-data";
import { PublicShell } from "@/layouts/public-shell";
import { Brain, Compass, ShieldCheck } from "lucide-react";

export const Route = createFileRoute("/experts")({
  head: () =>
    meta(
      "Experts — senior diagnosis before you commit a budget",
      "Work with senior experts and consultants who diagnose the real problem, then recommend the delivery shape that fits.",
    ),
  component: ExpertsPage,
});

function ExpertsPage() {
  const query = useTalent({ providerType: "expert" });
  return (
    <PublicShell>
      <PageHero
        eyebrow="Experts"
        title="Diagnosis first. Spend second."
        body="Senior experts and consultants who tell you what the problem actually is — including when the answer is that you do not need a project at all."
        primary={{ label: "Book a consultation", to: "/consultation" }}
        secondary={{ label: "Describe your problem", to: "/explore" }}
      />
      <Section muted>
        <SectionIntro title="What an expert engagement looks like" />
        <FeatureGrid
          items={[
            { title: "Diagnose", body: "A narrow, priced first milestone that converts unknowns into findings.", icon: Compass },
            { title: "Recommend", body: "A delivery shape with scope, price band and trade-offs written down.", icon: Brain },
            { title: "Assure", body: "Optional oversight while the work is delivered by whoever fits best.", icon: ShieldCheck },
          ]}
        />
      </Section>
      <Section>
        <SectionIntro title="Experts available now" />
        <div className="mt-8">
          <CatalogSection query={query} keyOf={(p) => p.id} render={(p) => <TalentCard provider={p} />} />
        </div>
      </Section>
      <CTABanner />
    </PublicShell>
  );
}
