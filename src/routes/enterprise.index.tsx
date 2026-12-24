import { createFileRoute } from "@tanstack/react-router";

import { WorkGraph } from "@/components/marketing/work-graph";
import { CTABanner, FeatureGrid, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { enterprisePillars } from "@/features/marketing/content";
import { PublicShell } from "@/layouts/public-shell";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/enterprise/")({
  head: () =>
    meta(
      "Enterprise — workforce, vendors and procurement in one system",
      "Blend internal and external capacity, run private talent pools, enforce procurement policy and report on verified outcomes.",
    ),
  component: EnterprisePage,
});

function EnterprisePage() {
  const tr = useTr();
  return (
    <PublicShell>
      <PageHero
        eyebrow={tr("Enterprise")}
        title={tr("One standard across every unit and vendor.")}
        body={tr("Workforce planning, private pools, vendor management, procurement policy and outcome analytics — governed centrally, used locally.")}
        primary={{ label: tr("Talk to us"), to: "/contact" }}
        secondary={{ label: tr("Read the trust page"), to: "/trust" }}
      />
      <Section muted>
        <SectionIntro title={tr("What enterprise adds")} />
        <FeatureGrid items={enterprisePillars} />
      </Section>
      <Section>
        <SectionIntro
          eyebrow={tr("Workforce graph")}
          title={tr("Every provider, pool and vendor in one network")}
          body={tr("Enterprise workforce supply mapped as one governed graph instead of scattered contracts.")}
        />
        <WorkGraph className="mx-auto mt-8" />

      </Section>
      <Section muted>
        <SectionIntro
          title={tr("Ready for your stack")}
          body={tr("Architected for single sign-on, HRIS, finance and ticketing integration, with role-based access and audit trails throughout.")}
        />
        <FeatureGrid
          columns={3}
          items={[
            { title: tr("Access control"), body: tr("Roles, scopes and least-privilege access per business unit.") },
            { title: tr("Audit trails"), body: tr("Every scope change, approval and acceptance is recorded.") },
            { title: tr("Data controls"), body: tr("Retention, export and deletion handled as policy, not favour.") },
          ]}
        />
      </Section>
      <CTABanner
        title={tr("Let's map this to your organisation")}
        body={tr("We will walk through workforce mix, procurement policy and the reporting your board expects.")}
        primary={{ label: tr("Contact us"), to: "/contact" }}
        secondary={{ label: tr("See case studies"), to: "/case-studies" }}
      />
    </PublicShell>
  );
}
