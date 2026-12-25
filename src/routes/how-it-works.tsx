import { createFileRoute } from "@tanstack/react-router";

import { WorkGraph } from "@/components/marketing/work-graph";
import { CTABanner, FeatureGrid, NumberedTimeline, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { journeySteps, solveWays, trustPillars } from "@/features/marketing/content";
import { PublicShell } from "@/layouts/public-shell";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/how-it-works")({
  head: () =>
    meta(
      "How it works — from problem to verified outcome",
      "Discovery, scope, funding, execution, QA, acceptance and proof of work. See exactly what happens at each step.",
    ),
  component: HowItWorksPage,
});

function HowItWorksPage() {
  const tr = useTr();
  return (
    <PublicShell>
      <PageHero
        eyebrow={tr("How it works")}
        title={tr("Problem in. Verified outcome out.")}
        body={tr("Seven steps, each with something written down: scope, price, criteria, evidence. Nothing important is left to memory.")}
        primary={{ label: tr("Start AI discovery"), to: "/explore" }}
        secondary={{ label: tr("See case studies"), to: "/case-studies" }}
      />
      <Section>
        <SectionIntro
          eyebrow={tr("The pipeline")}
          title={tr("One spine, from problem to proof")}
          body={tr("Work moves along a single pipeline. Every node is a checkpoint you can see, price and verify.")}
        />
        <WorkGraph className="mx-auto mt-8" />

      </Section>
      <Section muted>
        <SectionIntro title={tr("The journey")} body={tr("Every engagement follows the same spine, whatever its size.")} />
        <NumberedTimeline steps={journeySteps} />
      </Section>
      <Section>
        <SectionIntro title={tr("Choose the delivery shape")} body={tr("Discovery recommends one, you decide.")} />
        <FeatureGrid items={solveWays.map((w) => ({ title: w.title, body: w.body, icon: w.icon }))} />
      </Section>
      <Section>
        <SectionIntro title={tr("What protects you throughout")} />
        <FeatureGrid items={trustPillars} />
      </Section>
      <CTABanner />
    </PublicShell>
  );
}
