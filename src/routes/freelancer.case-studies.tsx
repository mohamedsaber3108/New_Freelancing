import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Panel } from "@/design-system/primitives";
import { Bullets, ConfirmAction, FreelancerShell, KeyValue, Section, StatusPill } from "@/features/freelancer/kit";
import { useCaseStudies } from "@/hooks/use-freelancer";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/freelancer/case-studies")({
  head: () =>
    meta("Case studies — USAM freelancer", "Problem, approach, result and proof for the work clients care about."),
  component: CaseStudiesPage,
});

function CaseStudiesPage() {
  const tr = useTr();
  const caseStudies = useCaseStudies();

  return (
    <FreelancerShell
      title={tr("Case studies")}
      description={tr("Long-form proof: the problem, what you did, and the measured result.")}
    >
      <AsyncState query={caseStudies} skeleton={<GridSkeleton count={2} />} isEmpty={(d) => d.results.length === 0}>
        {(data) => (
          <div className="space-y-6">
            {data.results.map((study) => (
              <Section
                key={study.id}
                title={tr(study.title)}
                description={study.client}
                action={<StatusPill status={study.published ? "published" : "draft"} />}
              >
                <Panel className="space-y-5">
                  <div>
                    <h3 className="text-sm font-semibold">{tr("Problem")}</h3>
                    <p className="mt-1 text-sm text-muted-foreground">{study.problem}</p>
                  </div>
                  <div>
                    <h3 className="text-sm font-semibold">{tr("Approach")}</h3>
                    <Bullets items={study.approach} />
                  </div>
                  <div>
                    <h3 className="text-sm font-semibold">{tr("Result")}</h3>
                    <p className="mt-1 text-sm text-muted-foreground">{study.result}</p>
                  </div>
                  <KeyValue items={study.metrics.map((m) => ({ label: m.metric, value: m.value }))} />
                  <div className="flex flex-wrap gap-2">
                    {study.proof.map((proof) => (
                      <Badge key={proof} variant="outline">
                        {proof}
                      </Badge>
                    ))}
                  </div>
                  {!study.published ? (
                    <ConfirmAction
                      trigger={<Button size="sm">{tr("Publish case study")}</Button>}
                      title={tr("Publish this case study?")}
                      description={tr("Publishing makes the client name, metrics and proof visible on your public profile.")}
                      details={[
                        { label: "Client", value: study.client },
                        { label: tr("Proof items"), value: study.proof.length },
                      ]}
                      acknowledgement={tr("I confirm the client agreed to have this work shared publicly.")}
                      confirmLabel={tr("Publish")}
                      onConfirm={() => undefined}
                    />
                  ) : null}
                </Panel>
              </Section>
            ))}
          </div>
        )}
      </AsyncState>
    </FreelancerShell>
  );
}
