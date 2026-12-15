import { MoneyAmount } from "@/design-system/money-amount";
import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, EmptyState, GridSkeleton } from "@/components/states/state-views";
import { Panel, StatCard } from "@/design-system/primitives";
import { FreelancerShell, MetricBar, Section, money } from "@/features/freelancer/kit";
import { useFreelancerAnalytics } from "@/hooks/use-freelancer";

export const Route = createFileRoute("/freelancer/analytics")({
  head: () =>
    meta(
      "Analytics — USAM freelancer",
      "Revenue, win rate, conversion, average project, retention, utilisation, response time, rating and outcomes.",
    ),
  component: AnalyticsPage,
});

const NO_DATA = "No data yet";

const pct = (value: number | null) => (value === null ? NO_DATA : `${value}%`);

function AnalyticsPage() {
  const analytics = useFreelancerAnalytics();
  return (
    <FreelancerShell title="Analytics" description="What is actually working, measured over time.">
      <AsyncState query={analytics} skeleton={<GridSkeleton count={4} />}>
        {(data) => (
          <div className="space-y-8">
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <StatCard label="Win rate" value={pct(data.winRatePct)} />
              <StatCard label="Conversion" value={pct(data.conversionPct)} />
              <StatCard
                label="Average project"
                value={
                  data.averageProject === null
                    ? NO_DATA
                    : money(data.averageProject, data.currency ?? undefined)
                }
              />
              <StatCard label="Client retention" value={pct(data.retentionPct)} />
            </div>

            <Section title="Revenue trend">
              {data.revenue.length === 0 ? (
                <EmptyState
                  title={NO_DATA}
                  body="Revenue appears here after a client pays into a project."
                />
              ) : (
                <Panel className="space-y-3">
                  {data.revenue.map((row) => {
                    const max = Math.max(1, ...data.revenue.map((item) => item.value));
                    return (
                      <div key={row.month} className="space-y-1">
                        <div className="flex justify-between text-xs text-muted-foreground">
                          <span>{row.month}</span>
                          <span><MoneyAmount amount={row.value} currency={"USD"} maximumFractionDigits={0} /></span>
                        </div>
                        <div className="h-2.5 overflow-hidden rounded-full bg-muted">
                          <div
                            className="h-full rounded-full bg-primary"
                            style={{ width: `${(row.value / max) * 100}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </Panel>
              )}
            </Section>

            <div className="grid gap-6 lg:grid-cols-2">
              <Section title="Pipeline funnel">
                {data.funnel.length === 0 ? (
                  <EmptyState title={NO_DATA} body="Send a proposal to start your funnel." />
                ) : (
                  <Panel className="space-y-3">
                    {data.funnel.map((stage) => (
                      <MetricBar
                        key={stage.stage}
                        label={stage.stage}
                        value={stage.count}
                        max={Math.max(1, ...data.funnel.map((item) => item.count))}
                        hint={`${stage.count}`}
                      />
                    ))}
                  </Panel>
                )}
              </Section>

              <Section title="Working habits">
                <Panel className="space-y-4">
                  {data.utilisationPct === null ? (
                    <div className="flex items-center justify-between text-sm">
                      <span className="font-medium">Utilisation</span>
                      <span className="text-muted-foreground">{NO_DATA}</span>
                    </div>
                  ) : (
                    <MetricBar label="Utilisation" value={data.utilisationPct} />
                  )}
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-medium">Average response time</span>
                    <span className="text-muted-foreground">
                      {data.responseTimeHours === null ? NO_DATA : `${data.responseTimeHours}h`}
                    </span>
                  </div>
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-medium">Rating</span>
                    <span className="text-muted-foreground">
                      {data.rating === null ? NO_DATA : `${data.rating} / 5`}
                    </span>
                  </div>
                </Panel>
              </Section>
            </div>

            <Section
              title="Outcome performance"
              description="How your delivered results compare with the benchmark."
            >
              {data.outcomePerformance.length === 0 ? (
                <EmptyState
                  title={NO_DATA}
                  body="Outcome results appear after you deliver a project."
                />
              ) : (
                <Panel>
                  <ul className="divide-y divide-border">
                    {data.outcomePerformance.map((item) => (
                      <li
                        key={item.metric}
                        className="flex flex-wrap items-center justify-between gap-2 py-3 text-sm"
                      >
                        <span className="font-medium">{item.metric}</span>
                        <span>{item.value}</span>
                        <span className="text-muted-foreground">Benchmark {item.benchmark}</span>
                      </li>
                    ))}
                  </ul>
                </Panel>
              )}
            </Section>
          </div>
        )}
      </AsyncState>
    </FreelancerShell>
  );
}
