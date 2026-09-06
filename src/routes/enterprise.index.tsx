import { createFileRoute } from "@tanstack/react-router";

import { Scene3D } from "@/components/three/scene-3d";
import { CTABanner, FeatureGrid, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { enterprisePillars } from "@/features/marketing/content";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/enterprise/")({
  head: () =>
    meta(
      "Enterprise — workforce, vendors and procurement in one system",
      "Blend internal and external capacity, run private talent pools, enforce procurement policy and report on verified outcomes.",
    ),
  component: EnterprisePage,
});

function EnterprisePage() {
  return (
    <PublicShell>
      <PageHero
        eyebrow="Enterprise"
        title="One standard across every unit and vendor."
        body="Workforce planning, private pools, vendor management, procurement policy and outcome analytics — governed centrally, used locally."
        primary={{ label: "Talk to us", to: "/contact" }}
        secondary={{ label: "Read the trust page", to: "/trust" }}
      />
      <Section muted>
        <SectionIntro title="What enterprise adds" />
        <FeatureGrid items={enterprisePillars} />
      </Section>
      <Section>
        <SectionIntro
          eyebrow="Workforce graph"
          title="Every provider, pool and vendor in one network"
          body="Enterprise workforce supply mapped as one governed graph instead of scattered contracts."
        />
        <Scene3D
          variant="talent-network"
          label="Network of talent pools, vendors and internal teams around a governance core"
          className="mt-8 h-[280px] w-full sm:h-[360px]"
        />
      </Section>
      <Section muted>
        <SectionIntro
          title="Ready for your stack"
          body="Architected for single sign-on, HRIS, finance and ticketing integration, with role-based access and audit trails throughout."
        />
        <FeatureGrid
          columns={3}
          items={[
            { title: "Access control", body: "Roles, scopes and least-privilege access per business unit." },
            { title: "Audit trails", body: "Every scope change, approval and acceptance is recorded." },
            { title: "Data controls", body: "Retention, export and deletion handled as policy, not favour." },
          ]}
        />
      </Section>
      <CTABanner
        title="Let's map this to your organisation"
        body="We will walk through workforce mix, procurement policy and the reporting your board expects."
        primary={{ label: "Contact us", to: "/contact" }}
        secondary={{ label: "See case studies", to: "/case-studies" }}
      />
    </PublicShell>
  );
}
