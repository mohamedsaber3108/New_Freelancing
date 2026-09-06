import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Panel, StatCard } from "@/design-system/primitives";
import { FreelancerShell, MetricBar, Section, money } from "@/features/freelancer/kit";
import { useFreelancerAnalytics } from "@/hooks/use-freelancer";

export const Route = createFileRoute("/freelancer/analytics")({
  head: () =>
    meta(
      "Analytics — Ovria freelancer",
      "Revenue, win rate, conversion, average project, retention, utilisation, response time, rating and outcomes.",
    ),
  component: AnalyticsPage,
});

function AnalyticsPage() {
  const analytics = useFreelancerAnalytics();
  return (
    <FreelancerShell title="Analytics" description="What is actually working, measured over time.">
      <AsyncState query={analytics} skeleton={<GridSkeleton count={4} />}>
        {(data) => (
          <div className="space-y-8">
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <StatCard label="Win rate" value={`${data.winRatePct}%`} />
              <StatCard label="Conversion" value={`${data.conversionPct}%`} />
              <StatCard label="Average project" value={money(data.averageProject)} />
              <StatCard label="Client retention" value={`${data.retentionPct}%`} />
            </div>

            <Section title="Revenue trend">
              <Panel className="space-y-3">
                {data.revenue.map((row) => {
                  const max = Math.max(...data.revenue.map((item) => item.value));
                  return (
                    <div key={row.month} className="space-y-1">
                      <div className="flex justify-between text-xs text-muted-foreground">
                        <span>{row.month}</span>
                        <span>{money(row.value)}</span>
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
            </Section>

            <div className="grid gap-6 lg:grid-cols-2">
              <Section title="Pipeline funnel">
                <Panel className="space-y-3">
                  {data.funnel.map((stage) => (
                    <MetricBar
                      key={stage.stage}
                      label={stage.stage}
                      value={stage.count}
                      max={Math.max(...data.funnel.map((item) => item.count))}
                      hint={`${stage.count}`}
                    />
                  ))}
                </Panel>
              </Section>

              <Section title="Working habits">
                <Panel className="space-y-4">
                  <MetricBar label="Utilisation" value={data.utilisationPct} />
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-medium">Average response time</span>
                    <span className="text-muted-foreground">{data.responseTimeHours}h</span>
                  </div>
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-medium">Rating</span>
                    <span className="text-muted-foreground">{data.rating} / 5</span>
                  </div>
                </Panel>
              </Section>
            </div>

            <Section title="Outcome performance" description="How your delivered results compare with the benchmark.">
              <Panel>
                <ul className="divide-y divide-border">
                  {data.outcomePerformance.map((item) => (
                    <li key={item.metric} className="flex flex-wrap items-center justify-between gap-2 py-3 text-sm">
                      <span className="font-medium">{item.metric}</span>
                      <span>{item.value}</span>
                      <span className="text-muted-foreground">Benchmark {item.benchmark}</span>
                    </li>
                  ))}
                </ul>
              </Panel>
            </Section>
          </div>
        )}
      </AsyncState>
    </FreelancerShell>
  );
}
