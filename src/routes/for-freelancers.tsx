import { createFileRoute } from "@tanstack/react-router";

import { CTABanner, FeatureGrid, NumberedTimeline, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { freelancerBenefits } from "@/features/marketing/content";
import { PublicShell } from "@/layouts/public-shell";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/for-freelancers")({
  head: () =>
    meta(
      "For freelancers — matched to problems you actually solve",
      "Fewer proposals, better contracts. Package services, run funded milestones and build reputation from verified outcomes.",
    ),
  component: ForFreelancersPage,
});

function ForFreelancersPage() {
  const tr = useTr();
  return (
    <PublicShell>
      <PageHero
        eyebrow={tr("For freelancers")}
        title={tr("Stop bidding. Start being matched.")}
        body={tr("Your profile is read as capability, not keywords. When a problem fits what you do, you are put in front of it with the reasoning shown to the client.")}
        primary={{ label: tr("Create your profile"), to: "/explore" }}
        secondary={{ label: tr("See pricing"), to: "/pricing" }}
      />
      <Section muted>
        <SectionIntro title={tr("An operating system for independent work")} />
        <FeatureGrid items={freelancerBenefits} />
      </Section>
      <Section>
        <SectionIntro title={tr("How a contract runs")} />
        <NumberedTimeline
          steps={[
            { label: "Matched", body: tr("A problem arrives with scope already drafted.") },
            { label: "Agreed", body: tr("You adjust scope, price and dates, then sign.") },
            { label: "Funded", body: tr("The milestone is funded before you start work.") },
            { label: "Delivered", body: tr("QA, client review, acceptance and proof filed.") },
          ]}
        />
      </Section>
      <CTABanner
        title={tr("Ready to work on better problems?")}
        body={tr("Build your profile once, then let matching bring the right engagements to you.")}
        primary={{ label: tr("Get started"), to: "/explore" }}
        secondary={{ label: tr("Read the guides"), to: "/blog" }}
      />
    </PublicShell>
  );
}
