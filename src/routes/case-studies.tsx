import { createFileRoute } from "@tanstack/react-router";
import { motion } from "motion/react";

import { CTABanner, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { Badge } from "@/components/ui/badge";
import { caseStudies } from "@/features/marketing/content";
import { fadeUp, stagger } from "@/animations/presets";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/case-studies")({
  head: () =>
    meta(
      "Case studies — problem, work, evidence, result",
      "Examples of how an engagement is documented in four parts: the problem, the work, the evidence filed and the result.",
    ),
  component: CaseStudiesPage,
});

function CaseStudiesPage() {
  return (
    <PublicShell>
      <PageHero
        eyebrow="Case studies"
        title="How a case is documented."
        body="These are illustrative examples. They are not results from real customers. Real case studies appear here once clients approve them."
        primary={{ label: "Start your own", to: "/explore" }}
      />
      <Section>
        <SectionIntro title="Example case studies" />
        <motion.div
          initial="hidden"
          whileInView="visible"
          viewport={{ once: true, amount: 0.15 }}
          variants={stagger(0.07)}
          className="mt-10 space-y-4"
        >
          {caseStudies.map((study) => (
            <motion.article
              key={study.slug}
              variants={fadeUp}
              className="rounded-lg border border-border bg-card p-7"
            >
              <div className="flex flex-wrap items-center gap-3">
                <Badge variant="outline">Example</Badge>
                <Badge variant="secondary">{study.sector}</Badge>
                <span className="text-sm font-medium text-primary">{study.metric}</span>
              </div>
              <h2 className="mt-3 text-xl font-semibold tracking-[-0.02em]">{study.title}</h2>
              <dl className="mt-6 grid gap-6 sm:grid-cols-4">
                {[
                  ["Problem", study.problem],
                  ["Work", study.work],
                  ["Evidence", study.evidence],
                  ["Result", study.result],
                ].map(([label, value]) => (
                  <div key={label}>
                    <dt className="text-xs uppercase tracking-[0.14em] text-muted-foreground">{label}</dt>
                    <dd className="mt-2 text-sm leading-relaxed">{value}</dd>
                  </div>
                ))}
              </dl>
            </motion.article>
          ))}
        </motion.div>
      </Section>
      <CTABanner />
    </PublicShell>
  );
}
