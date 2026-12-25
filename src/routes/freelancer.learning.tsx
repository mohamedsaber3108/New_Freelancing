import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, EmptyState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Panel } from "@/design-system/primitives";
import { FreelancerShell, MetricBar, Section, StatusPill } from "@/features/freelancer/kit";
import { useLearningPlan } from "@/hooks/use-freelancer";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/freelancer/learning")({
  head: () =>
    meta(
      "Learning — USAM freelancer",
      "Your roadmap, skill assessments, recommended resources and progress.",
    ),
  component: LearningPage,
});

function LearningPage() {
  const tr = useTr();
  const learning = useLearningPlan();

  return (
    <FreelancerShell
      title={tr("Learning")}
      description={tr("A roadmap tied to the work you want next, not generic courses.")}
    >
      <AsyncState query={learning} skeleton={<GridSkeleton count={3} />}>
        {(data) =>
          data.roadmap.length + data.assessments.length + data.resources.length === 0 ? (
            <EmptyState
              title={tr("No learning plan yet")}
              body={tr("Learning plans are not connected yet, so nothing is shown instead of made-up courses.")}
            />
          ) : (
            <div className="space-y-8">
              <Panel>
                <MetricBar label={tr("Roadmap progress")} value={data.progressPct} />
              </Panel>

              <Section title={tr("Roadmap")}>
                <ol className="space-y-3">
                  {data.roadmap.map((step) => (
                    <li key={step.id}>
                      <Panel className="flex flex-wrap items-center justify-between gap-3">
                        <div>
                          <h3 className="text-sm font-semibold">{tr(step.title)}</h3>
                          <p className="text-sm text-muted-foreground">{step.outcome}</p>
                        </div>
                        <div className="flex items-center gap-2">
                          <Badge variant="outline">{step.weeks}{" "}{tr("weeks")}</Badge>
                          <StatusPill status={step.status} />
                        </div>
                      </Panel>
                    </li>
                  ))}
                </ol>
              </Section>

              <Section title={tr("Skill assessments")}>
                <Panel>
                  <ul className="divide-y divide-border">
                    {data.assessments.map((assessment) => (
                      <li
                        key={assessment.skill}
                        className="flex items-center justify-between gap-3 py-3 text-sm"
                      >
                        <span className="font-medium">{tr(assessment.skill)}</span>
                        <span className="text-muted-foreground">
                          {assessment.takenAt
                            ? `${assessment.score}% · ${assessment.takenAt}`
                            : tr("Not taken yet")}
                        </span>
                      </li>
                    ))}
                  </ul>
                </Panel>
              </Section>

              <Section title={tr("Recommended resources")}>
                <div className="grid gap-3 md:grid-cols-2">
                  {data.resources.map((resource) => (
                    <Panel key={resource.title} className="space-y-1">
                      <h3 className="text-sm font-semibold">{tr(resource.title)}</h3>
                      <p className="text-sm text-muted-foreground">
                        {resource.type} · {resource.provider} · {resource.hours}h
                      </p>
                    </Panel>
                  ))}
                </div>
              </Section>
            </div>
          )
        }
      </AsyncState>
    </FreelancerShell>
  );
}
