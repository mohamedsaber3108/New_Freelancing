import { createFileRoute } from "@tanstack/react-router";

import { CTABanner, FeatureGrid, NumberedTimeline, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { freelancerBenefits } from "@/features/marketing/content";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/for-freelancers")({
  head: () =>
    meta(
      "For freelancers — matched to problems you actually solve",
      "Fewer proposals, better contracts. Package services, run funded milestones and build reputation from verified outcomes.",
    ),
  component: ForFreelancersPage,
});

function ForFreelancersPage() {
  return (
    <PublicShell>
      <PageHero
        eyebrow="For freelancers"
        title="Stop bidding. Start being matched."
        body="Your profile is read as capability, not keywords. When a problem fits what you do, you are put in front of it with the reasoning shown to the client."
        primary={{ label: "Create your profile", to: "/explore" }}
        secondary={{ label: "See pricing", to: "/pricing" }}
      />
      <Section muted>
        <SectionIntro title="An operating system for independent work" />
        <FeatureGrid items={freelancerBenefits} />
      </Section>
      <Section>
        <SectionIntro title="How a contract runs" />
        <NumberedTimeline
          steps={[
            { label: "Matched", body: "A problem arrives with scope already drafted." },
            { label: "Agreed", body: "You adjust scope, price and dates, then sign." },
            { label: "Funded", body: "The milestone is funded before you start work." },
            { label: "Delivered", body: "QA, client review, acceptance and proof filed." },
          ]}
        />
      </Section>
      <CTABanner
        title="Ready to work on better problems?"
        body="Build your profile once, then let matching bring the right engagements to you."
        primary={{ label: "Get started", to: "/explore" }}
        secondary={{ label: "Read the guides", to: "/blog" }}
      />
    </PublicShell>
  );
}
