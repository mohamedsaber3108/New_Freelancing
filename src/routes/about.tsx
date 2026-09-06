import { createFileRoute } from "@tanstack/react-router";

import { CTABanner, FeatureGrid, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/about")({
  head: () =>
    meta(
      "About — why we started from the problem",
      "We built a platform where work begins with the outcome you need, and ends with evidence that it was delivered.",
    ),
  component: AboutPage,
});

function AboutPage() {
  return (
    <PublicShell>
      <PageHero
        eyebrow="About"
        title="Marketplaces sell hours. We route outcomes."
        body="Most platforms ask you to already know the answer: which role, how long, at what rate. We think that question comes far too early."
      />
      <Section>
        <div className="grid gap-10 lg:grid-cols-2">
          <SectionIntro title="What we believe" />
          <div className="space-y-5 text-muted-foreground">
            <p>
              A brief is a guess written under time pressure. When it is wrong, everyone discovers it
              halfway through, and the argument that follows is expensive for both sides.
            </p>
            <p>
              Starting from the problem keeps every option open — an expert, a packaged service, a
              squad, or a fully managed outcome — until there is enough information to choose well.
            </p>
            <p>
              And when work ends, it should end with evidence. Proof of work is the artefact we care
              most about: it protects clients, and it compounds into a provider's reputation.
            </p>
          </div>
        </div>
      </Section>
      <Section muted>
        <SectionIntro title="How we work" />
        <FeatureGrid
          items={[
            { title: "Write it down", body: "Scope, criteria and price exist before money moves." },
            { title: "Show the reasoning", body: "Matching explains itself; nothing is a black box." },
            { title: "Prove the result", body: "Acceptance is evidence checked against agreed criteria." },
          ]}
        />
      </Section>
      <CTABanner
        title="Come and build with us"
        body="We are hiring across product, engineering, delivery and trust."
        primary={{ label: "Contact us", to: "/contact" }}
        secondary={{ label: "Read the blog", to: "/blog" }}
      />
    </PublicShell>
  );
}
