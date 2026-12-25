import { createFileRoute } from "@tanstack/react-router";

import { CTABanner, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { Badge } from "@/components/ui/badge";
import { caseStudies } from "@/features/marketing/content";
import { PublicShell } from "@/layouts/public-shell";
import { Reveal } from "@/components/motion/reveal";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/case-studies")({
  head: () =>
    meta(
      "Case studies — problem, work, evidence, result",
      "Examples of how an engagement is documented in four parts: the problem, the work, the evidence filed and the result.",
    ),
  component: CaseStudiesPage,
});

function CaseStudiesPage() {
  const tr = useTr();
  return (
    <PublicShell>
      <PageHero
        eyebrow={tr("Case studies")}
        title={tr("How a case is documented.")}
        body={tr("These are illustrative examples. They are not results from real customers. Real case studies appear here once clients approve them.")}
        primary={{ label: tr("Start your own"), to: "/explore" }}
      />
      <Section>
        <SectionIntro title={tr("Example case studies")} />
        <Reveal className="mt-10 space-y-4">
          {caseStudies.map((study) => (
            <article key={study.slug} className="rounded-lg border border-border bg-card p-7">
              <div className="flex flex-wrap items-center gap-3">
                <Badge variant="outline">{tr("Example")}</Badge>
                <Badge variant="secondary">{tr(study.sector)}</Badge>
                <span className="text-sm font-medium text-primary">{tr(study.metric)}</span>
              </div>
              <h2 className="mt-3 text-xl font-semibold tracking-[-0.02em]">{tr(study.title)}</h2>
              <dl className="mt-6 grid gap-6 sm:grid-cols-4">
                {[
                  ["Problem", study.problem],
                  ["Work", study.work],
                  ["Evidence", study.evidence],
                  ["Result", study.result],
                ].map(([label, value]) => (
                  <div key={label}>
                    <dt className="text-xs uppercase tracking-[0.14em] text-muted-foreground">
                      {tr(label)}
                    </dt>
                    <dd className="mt-2 text-sm leading-relaxed">{tr(value)}</dd>
                  </div>
                ))}
              </dl>
            </article>
          ))}
        </Reveal>
      </Section>
      <CTABanner />
    </PublicShell>
  );
}
