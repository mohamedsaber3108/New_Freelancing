import { createFileRoute } from "@tanstack/react-router";

import { CTABanner, FeatureGrid, NumberedTimeline, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { businessFlow } from "@/features/marketing/content";
import { PublicShell } from "@/layouts/public-shell";
import { Boxes, ClipboardCheck, Layers, LineChart } from "lucide-react";

export const Route = createFileRoute("/for-business")({
  head: () =>
    meta(
      "For business — capacity without the hiring cycle",
      "Bring a problem, get scope, funded milestones, live monitoring and a verified outcome. Build a private talent pool as you go.",
    ),
  component: ForBusinessPage,
});

function ForBusinessPage() {
  return (
    <PublicShell>
      <PageHero
        eyebrow="For business"
        title="Capacity that arrives already scoped."
        body="Your team brings the goal. The platform brings the plan, the people and the evidence that it worked."
        primary={{ label: "Describe your problem", to: "/explore" }}
        secondary={{ label: "Compare plans", to: "/pricing" }}
      />
      <Section muted>
        <SectionIntro title="From problem to outcome" />
        <NumberedTimeline steps={businessFlow.map((s) => ({ label: s.title, body: s.body }))} />
      </Section>
      <Section>
        <SectionIntro title="Built for teams running several engagements" />
        <FeatureGrid
          columns={4}
          items={[
            { title: "Private talent pool", body: "Keep the people who already know your product.", icon: Layers },
            { title: "Saved squads", body: "Re-assemble a proven team in one click.", icon: Boxes },
            { title: "Approvals & budgets", body: "Spend guards and approval chains inside the flow.", icon: ClipboardCheck },
            { title: "Delivery analytics", body: "Cycle time, slippage and acceptance rates.", icon: LineChart },
          ]}
        />
      </Section>
      <CTABanner />
    </PublicShell>
  );
}
