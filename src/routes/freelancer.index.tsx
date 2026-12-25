import { MoneyAmount } from "@/design-system/money-amount";
import { createFileRoute, Link } from "@tanstack/react-router";
import { AlertTriangle, ArrowRight, CalendarClock, Sparkles } from "lucide-react";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Panel, StatCard } from "@/design-system/primitives";
import {
  AIPanel,
  Bullets,
  ConfirmAction,
  FreelancerShell,
  MetricBar,
  RiskBadge,
  Section,
  money,
} from "@/features/freelancer/kit";
import { PlanPanel, ProfileStrengthCard } from "@/features/freelancer/growth";
import { useFreelancerOverview } from "@/hooks/use-freelancer";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/freelancer/")({
  head: () =>
    meta(
      "Freelancer dashboard — USAM",
      "Revenue, pipeline, active projects, deadlines, utilisation, win rate, reputation and AI recommendations in one place.",
    ),
  component: FreelancerDashboard,
});

function FreelancerDashboard() {
  const tr = useTr();
  const overview = useFreelancerOverview();

  return (
    <FreelancerShell
      title={tr("Your practice today")}
      description={tr("Revenue, pipeline, delivery and the decisions that need you.")}
      actions={
        <Button asChild size="sm">
          <Link to="/freelancer/opportunities">
            {tr("See opportunities")}
            <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
          </Link>
        </Button>
      }
    >
      <AsyncState query={overview} skeleton={<GridSkeleton count={4} />}>
        {(data) => (
          <div className="space-y-8">
            <Panel variant="brand" className="flex flex-wrap items-center justify-between gap-3">
              <p className="flex items-center gap-2 text-sm font-medium">
                <Sparkles className="size-4 text-primary" aria-hidden />
                {data.headline}
              </p>
              <Badge variant="secondary" className="capitalize">
                {data.availability === "limited" ? tr("Limited availability") : data.availability}
              </Badge>
            </Panel>

            <div className="grid gap-6 lg:grid-cols-2">
              <ProfileStrengthCard />
              <PlanPanel />
            </div>

            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              {data.metrics.map((metric) => (
                <StatCard
                  key={metric.id}
                  label={tr(metric.label)}
                  value={metric.value}
                  {...(metric.delta ? { delta: metric.delta } : {})}
                  tone={metric.tone ?? "neutral"}
                />
              ))}
            </div>

            <div className="grid gap-6 lg:grid-cols-3">
              <Section title={tr("Revenue and pipeline")} description={tr("Last six months, earned versus open pipeline.")}>
                <Panel className="space-y-3">
                  {data.revenue.map((row) => {
                    const max = Math.max(...data.revenue.map((r) => r.earned + r.pipeline));
                    return (
                      <div key={row.month} className="space-y-1">
                        <div className="flex justify-between text-xs text-muted-foreground">
                          <span>{row.month}</span>
                          <span>
                            <MoneyAmount amount={row.earned} currency={"USD"} maximumFractionDigits={0} />{" "}{tr("earned")}{" · "}<MoneyAmount amount={row.pipeline} currency={"USD"} maximumFractionDigits={0} />{" "}{tr("pipeline")}
                          </span>
                        </div>
                        <div className="flex h-2.5 gap-1 overflow-hidden rounded-full bg-muted">
                          <div className="rounded-full bg-primary" style={{ width: `${(row.earned / max) * 100}%` }} />
                          <div className="rounded-full bg-primary/30" style={{ width: `${(row.pipeline / max) * 100}%` }} />
                        </div>
                      </div>
                    );
                  })}
                </Panel>
              </Section>

              <Section title={tr("Delivery health")} description={tr("Where each active project stands.")}>
                <Panel className="space-y-4">
                  {data.activeProjects.map((project) => (
                    <div key={project.id} className="space-y-1.5">
                      <div className="flex items-center justify-between gap-2 text-sm">
                        <Link to="/freelancer/projects" className="font-medium hover:underline">
                          {project.name}
                        </Link>
                        <Badge variant="outline">{tr(project.state)}</Badge>
                      </div>
                      <p className="text-xs text-muted-foreground">{project.client}</p>
                      <MetricBar label={tr("Progress")} value={project.progress} />
                    </div>
                  ))}
                </Panel>
              </Section>

              <Section title={tr("Upcoming deadlines")} description={tr("Next milestones and their risk.")}>
                <Panel className="space-y-3">
                  {data.deadlines.map((deadline) => (
                    <div key={deadline.id} className="flex items-start justify-between gap-3 border-b border-border pb-3 last:border-0 last:pb-0">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium">{deadline.milestone}</p>
                        <p className="truncate text-xs text-muted-foreground">
                          {deadline.project} · {deadline.client}
                        </p>
                        <p className="mt-1 flex items-center gap-1 text-xs text-muted-foreground">
                          <CalendarClock className="size-3.5" aria-hidden />
                          {deadline.dueAt}{" · "}{tr("in")}{" "}{deadline.daysLeft}{" "}{tr("days")}
                        </p>
                      </div>
                      <RiskBadge risk={deadline.risk} />
                    </div>
                  ))}
                </Panel>
              </Section>
            </div>

            <div className="grid gap-6 lg:grid-cols-3">
              <Section title={tr("Utilisation and capacity")}>
                <Panel className="space-y-4">
                  <MetricBar label={tr("Utilisation")} value={data.utilisationPct} hint={`${data.utilisationPct}% ${tr("of target")}`} />
                  <MetricBar
                    label={tr("Committed hours")}
                    value={data.capacityHours.committed}
                    max={data.capacityHours.committed + data.capacityHours.available}
                    hint={`${data.capacityHours.committed}${tr("h committed")} · ${data.capacityHours.available}${tr("h open")}`}
                  />
                  <MetricBar label={tr("Win rate")} value={data.winRatePct} />
                  <MetricBar label={tr("Repeat clients")} value={data.repeatClientsPct} />
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-medium">{tr("Reputation")}</span>
                    <span className="text-muted-foreground">{data.reputationScore} / 5</span>
                  </div>
                </Panel>
              </Section>

              <div className="space-y-4 lg:col-span-2">
                <Section
                  title={tr("AI recommendations")}
                  description={tr("Advice, never automatic action. Anything with consequences asks you first.")}
                >
                  <div className="grid gap-3 sm:grid-cols-2">
                    {data.recommendations.map((rec) => (
                      <AIPanel key={rec.id} title={tr(rec.title)}>
                        <p className="text-sm text-muted-foreground">{rec.rationale}</p>
                        <Bullets items={[rec.impact, `${tr("Confidence")} ${Math.round(rec.confidence * 100)}%`]} />
                        {rec.requiresConfirmation ? (
                          <ConfirmAction
                            trigger={
                              <Button size="sm" variant="outline">
                                {rec.action}
                              </Button>
                            }
                            title={rec.action}
                            description={tr("Review what this changes before it happens. Nothing is sent or committed until you confirm.")}
                            details={[
                              { label: "Recommendation", value: rec.title },
                              { label: tr("Expected impact"), value: rec.impact },
                              { label: "Confidence", value: `${Math.round(rec.confidence * 100)}%` },
                            ]}
                            acknowledgement={tr("I have read the recommendation and want to proceed with this action.")}
                            confirmLabel={rec.action}
                            onConfirm={() => undefined}
                          />
                        ) : (
                          <Button size="sm" variant="ghost">
                            {rec.action}
                          </Button>
                        )}
                      </AIPanel>
                    ))}
                  </div>
                </Section>
                {IS_MOCK_TRANSPORT ? (
                  <Panel variant="muted" className="flex items-start gap-2 text-sm text-muted-foreground">
                    <AlertTriangle className="mt-0.5 size-4 shrink-0 text-warning" aria-hidden />
                    {tr("This workspace uses demonstration data. No money moves and nothing is sent to a client in this phase.")}
                  </Panel>
                ) : null}
              </div>
            </div>
          </div>
        )}
      </AsyncState>
    </FreelancerShell>
  );
}
