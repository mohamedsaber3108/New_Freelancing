import { createFileRoute, Link } from "@tanstack/react-router";
import { AlertTriangle } from "lucide-react";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import { Panel } from "@/design-system/primitives";
import { AIPanel, Bullets, FreelancerShell, MetricBar, Section } from "@/features/freelancer/kit";
import { useCapacity } from "@/hooks/use-freelancer";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/freelancer/capacity")({
  head: () =>
    meta("Capacity — USAM freelancer", "Current workload, forecast weeks and honest advice about what you can take on."),
  component: CapacityPage,
});

function CapacityPage() {
  const tr = useTr();
  const capacity = useCapacity();
  return (
    <FreelancerShell
      title={tr("Capacity")}
      description={tr("What you have already promised, week by week.")}
      actions={
        <Button asChild size="sm" variant="outline">
          <Link to="/freelancer/availability">{tr("Edit availability")}</Link>
        </Button>
      }
    >
      <AsyncState query={capacity} skeleton={<GridSkeleton count={3} />}>
        {(data) => (
          <div className="space-y-8">
            {data.overbooked ? (
              <Panel variant="muted" className="flex items-start gap-2 text-sm">
                <AlertTriangle className="mt-0.5 size-4 shrink-0 text-warning" aria-hidden />
                {tr("You are overbooked. Something will slip unless you move a deadline or decline new work.")}
              </Panel>
            ) : null}

            <MetricBar label={tr("Utilisation")} value={data.utilisationPct} />

            <Section title={tr("Current workload")}>
              <Panel>
                <ul className="divide-y divide-border">
                  {data.workload.map((item) => (
                    <li key={item.project} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                      <span className="font-medium">{item.project}</span>
                      <span className="text-muted-foreground">{item.hoursPerWeek}{tr("h per week")}</span>
                      <span className="text-muted-foreground">{tr("until")}{" "}{item.until}</span>
                    </li>
                  ))}
                </ul>
              </Panel>
            </Section>

            <Section title={tr("Forecast")} description={tr("Committed hours against your capacity.")}>
              <Panel className="space-y-3">
                {data.forecast.map((week) => (
                  <MetricBar
                    key={week.week}
                    label={week.week}
                    value={week.committed}
                    max={week.capacity}
                    hint={`${week.committed}${tr("h of")} ${week.capacity}h`}
                  />
                ))}
              </Panel>
            </Section>

            <AIPanel title={tr("Capacity advice")}>
              <Bullets items={data.advice} />
            </AIPanel>
          </div>
        )}
      </AsyncState>
    </FreelancerShell>
  );
}
