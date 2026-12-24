import { createFileRoute } from "@tanstack/react-router";

import { CTABanner, FeatureGrid, NumberedTimeline, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { businessFlow } from "@/features/marketing/content";
import { PublicShell } from "@/layouts/public-shell";
import { Boxes, ClipboardCheck, Layers, LineChart } from "lucide-react";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/for-business")({
  head: () =>
    meta(
      "For business — capacity without the hiring cycle",
      "Bring a problem, get scope, funded milestones, live monitoring and a verified outcome. Build a private talent pool as you go.",
    ),
  component: ForBusinessPage,
});

function ForBusinessPage() {
  const tr = useTr();
  return (
    <PublicShell>
      <PageHero
        eyebrow={tr("For business")}
        title={tr("Capacity that arrives already scoped.")}
        body={tr("Your team brings the goal. The platform brings the plan, the people and the evidence that it worked.")}
        primary={{ label: tr("Describe your problem"), to: "/explore" }}
        secondary={{ label: tr("Compare plans"), to: "/pricing" }}
      />
      <Section muted>
        <SectionIntro title={tr("From problem to outcome")} />
        <NumberedTimeline steps={businessFlow.map((s) => ({ label: s.title, body: s.body }))} />
      </Section>
      <Section>
        <SectionIntro title={tr("Built for teams running several engagements")} />
        <FeatureGrid
          columns={4}
          items={[
            { title: tr("Private talent pool"), body: tr("Keep the people who already know your product."), icon: Layers },
            { title: tr("Saved squads"), body: tr("Re-assemble a proven team in one click."), icon: Boxes },
            { title: tr("Approvals & budgets"), body: tr("Spend guards and approval chains inside the flow."), icon: ClipboardCheck },
            { title: tr("Delivery analytics"), body: tr("Cycle time, slippage and acceptance rates."), icon: LineChart },
          ]}
        />
      </Section>
      <CTABanner />
    </PublicShell>
  );
}
