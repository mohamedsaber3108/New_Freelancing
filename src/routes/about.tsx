import { createFileRoute } from "@tanstack/react-router";

import { CTABanner, FeatureGrid, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { PublicShell } from "@/layouts/public-shell";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/about")({
  head: () =>
    meta(
      "About — why we started from the problem",
      "We built a platform where work begins with the outcome you need, and ends with evidence that it was delivered.",
    ),
  component: AboutPage,
});

function AboutPage() {
  const tr = useTr();
  return (
    <PublicShell>
      <PageHero
        eyebrow={tr("About")}
        title={tr("Marketplaces sell hours. We route outcomes.")}
        body={tr("Most platforms ask you to already know the answer: which role, how long, at what rate. We think that question comes far too early.")}
      />
      <Section>
        <div className="grid gap-10 lg:grid-cols-2">
          <SectionIntro title={tr("What we believe")} />
          <div className="space-y-5 text-muted-foreground">
            <p>
              {tr("A brief is a guess written under time pressure. When it is wrong, everyone discovers it halfway through, and the argument that follows is expensive for both sides.")}
            </p>
            <p>
              {tr("Starting from the problem keeps every option open — an expert, a packaged service, a squad, or a fully managed outcome — until there is enough information to choose well.")}
            </p>
            <p>
              {tr("And when work ends, it should end with evidence. Proof of work is the artefact we care most about: it protects clients, and it compounds into a provider's reputation.")}
            </p>
          </div>
        </div>
      </Section>
      <Section muted>
        <SectionIntro title={tr("How we work")} />
        <FeatureGrid
          items={[
            { title: tr("Write it down"), body: tr("Scope, criteria and price exist before money moves.") },
            { title: tr("Show the reasoning"), body: tr("Matching explains itself; nothing is a black box.") },
            { title: tr("Prove the result"), body: tr("Acceptance is evidence checked against agreed criteria.") },
          ]}
        />
      </Section>
      <CTABanner
        title={tr("Come and build with us")}
        body={tr("We are hiring across product, engineering, delivery and trust.")}
        primary={{ label: tr("Contact us"), to: "/contact" }}
        secondary={{ label: tr("Read the blog"), to: "/blog" }}
      />
    </PublicShell>
  );
}
