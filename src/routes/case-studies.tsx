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
      "Real engagements told in four parts: the problem, the work, the evidence filed and the result verified.",
    ),
  component: CaseStudiesPage,
});

function CaseStudiesPage() {
  return (
    <PublicShell>
      <PageHero
        eyebrow="Case studies"
        title="Evidence, not adjectives."
        body="Each story is structured the same way, because that is how proof of work is filed on the platform."
        primary={{ label: "Start your own", to: "/explore" }}
      />
      <Section>
        <SectionIntro title="Selected engagements" />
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
              className="rounded-2xl border border-border/70 bg-card p-7"
            >
              <div className="flex flex-wrap items-center gap-3">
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
