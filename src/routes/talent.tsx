import { createFileRoute } from "@tanstack/react-router";

import { CatalogSection } from "@/components/marketing/catalog-section";
import { CTABanner, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { TalentCard } from "@/components/marketplace/cards";
import { useTalent } from "@/hooks/use-platform-data";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/talent")({
  head: () =>
    meta(
      "Talent — freelancers, specialists and experts, matched to your problem",
      "Browse verified independent professionals matched on the problem you need solved, with explained reasoning and proof of past outcomes.",
    ),
  component: TalentPage,
});

function TalentPage() {
  const talent = useTalent();

  return (
    <PublicShell>
      <PageHero
        eyebrow="Talent"
        title="People matched to the problem, not to keywords."
        body="Freelancers, specialists, experts and consultants. Every profile carries verification, availability and evidence of delivered outcomes."
        primary={{ label: "Describe your problem", to: "/explore" }}
        secondary={{ label: "Book a consultation", to: "/consultation" }}
      />
      <Section>
        <SectionIntro title="Available now" body="Matching reasoning is shown on every card." />
        <div className="mt-8">
          <CatalogSection query={talent} keyOf={(p) => p.id} render={(p) => <TalentCard provider={p} />} />
        </div>
      </Section>
      <CTABanner />
    </PublicShell>
  );
}
