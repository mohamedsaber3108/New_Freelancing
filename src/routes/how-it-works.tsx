import { createFileRoute } from "@tanstack/react-router";

import { Scene3D } from "@/components/three/scene-3d";
import { CTABanner, FeatureGrid, NumberedTimeline, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { journeySteps, solveWays, trustPillars } from "@/features/marketing/content";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/how-it-works")({
  head: () =>
    meta(
      "How it works — from problem to verified outcome",
      "Discovery, scope, funding, execution, QA, acceptance and proof of work. See exactly what happens at each step.",
    ),
  component: HowItWorksPage,
});

function HowItWorksPage() {
  return (
    <PublicShell>
      <PageHero
        eyebrow="How it works"
        title="Problem in. Verified outcome out."
        body="Seven steps, each with something written down: scope, price, criteria, evidence. Nothing important is left to memory."
        primary={{ label: "Start AI discovery", to: "/explore" }}
        secondary={{ label: "See case studies", to: "/case-studies" }}
      />
      <Section>
        <SectionIntro
          eyebrow="Live view"
          title="One spine, from problem to proof"
          body="Work moves along a single pipeline. Every node is a checkpoint you can see, price and verify."
        />
        <Scene3D
          variant="outcome-graph"
          label="Pipeline from problem intake through scope, delivery and outcome verification"
          className="mt-8 h-[280px] w-full sm:h-[360px]"
        />
      </Section>
      <Section muted>
        <SectionIntro title="The journey" body="Every engagement follows the same spine, whatever its size." />
        <NumberedTimeline steps={journeySteps} />
      </Section>
      <Section>
        <SectionIntro title="Choose the delivery shape" body="Discovery recommends one, you decide." />
        <FeatureGrid items={solveWays.map((w) => ({ title: w.title, body: w.body, icon: w.icon }))} />
      </Section>
      <Section>
        <SectionIntro title="What protects you throughout" />
        <FeatureGrid items={trustPillars} />
      </Section>
      <CTABanner />
    </PublicShell>
  );
}
