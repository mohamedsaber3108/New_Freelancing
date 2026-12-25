import { createFileRoute } from "@tanstack/react-router";

import { CatalogSection } from "@/components/marketing/catalog-section";
import { CTABanner, FeatureGrid, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { TalentCard } from "@/components/marketplace/cards";
import { trustPillars } from "@/features/marketing/content";
import { useTalent } from "@/hooks/use-platform-data";
import { PublicShell } from "@/layouts/public-shell";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/trust")({
  head: () =>
    meta(
      "Trust — verification, payment protection and proof of work",
      "How the platform verifies people, protects payments, runs QA and files evidence for every accepted outcome.",
    ),
  component: TrustPage,
});

function TrustPage() {
  const tr = useTr();
  const talent = useTalent();
  return (
    <PublicShell>
      <PageHero
        eyebrow={tr("Trust")}
        title={tr("Trust is a process, not a badge.")}
        body={tr("Verification tiers, funded milestones, structured QA and portable proof of work — applied to every engagement, of every size.")}
        primary={{ label: tr("Read the payments policy"), to: "/legal/payments" }}
        secondary={{ label: tr("Check platform status"), to: "/status" }}
      />
      <Section muted>
        <SectionIntro title={tr("Six things working in the background")} />
        <FeatureGrid items={trustPillars} />
      </Section>
      <Section>
        <SectionIntro title={tr("Verification in practice")} body={tr("Every profile shows its verification tier and availability.")} />
        <div className="mt-8">
          <CatalogSection query={talent} limit={3} keyOf={(p) => p.id} render={(p) => <TalentCard provider={p} />} />
        </div>
      </Section>
      <CTABanner />
    </PublicShell>
  );
}
