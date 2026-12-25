import { MoneyAmount } from "@/design-system/money-amount";
import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Panel } from "@/design-system/primitives";
import {
  Bullets,
  ConfirmAction,
  FreelancerShell,
  KeyValue,
  MetricBar,
  money,
  Section,
  StatusPill,
} from "@/features/freelancer/kit";
import { useRetainers } from "@/hooks/use-freelancer";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/freelancer/retainers")({
  head: () =>
    meta("Retainers — USAM freelancer", "Monthly capacity, included deliverables, usage, overages, renewal and pauses."),
  component: RetainersPage,
});

function RetainersPage() {
  const tr = useTr();
  const retainers = useRetainers();

  return (
    <FreelancerShell title={tr("Retainers")} description={tr("Recurring income with clear limits on what is included.")}>
      <AsyncState query={retainers} skeleton={<GridSkeleton count={2} />} isEmpty={(d) => d.results.length === 0}>
        {(data) => (
          <div className="space-y-6">
            {data.results.map((retainer) => (
              <Section
                key={retainer.id}
                title={retainer.client}
                description={`${money(retainer.monthlyValue, retainer.currency)} ${tr("per month")}`}
                action={<StatusPill status={retainer.status} />}
              >
                <Panel className="space-y-5">
                  <MetricBar
                    label={tr("Hours used this month")}
                    value={retainer.hoursUsed}
                    max={retainer.hoursIncluded}
                    hint={`${retainer.hoursUsed}${tr("h of")} ${retainer.hoursIncluded}h`}
                  />

                  <KeyValue
                    items={[
                      { label: "Renews", value: retainer.renewsAt },
                      { label: tr("Overage rate"), value: `${money(retainer.overageRate, retainer.currency)} / ${tr("hour")}` },
                      {
                        label: tr("Overage this month"),
                        value:
                          retainer.overageHours > 0 ? (
                            <Badge variant="outline" className="border-warning/40 text-warning">
                              {retainer.overageHours}h ·{" "}
                              <MoneyAmount amount={retainer.overageHours * retainer.overageRate} currency={retainer.currency} maximumFractionDigits={0} />
                            </Badge>
                          ) : (
                            "None"
                          ),
                      },
                    ]}
                  />

                  <div>
                    <h3 className="text-sm font-semibold">{tr("Included deliverables")}</h3>
                    <Bullets items={retainer.deliverables} />
                  </div>

                  <div className="flex flex-wrap gap-2">
                    <ConfirmAction
                      trigger={
                        <Button size="sm" variant="outline">
                          {retainer.status === "paused" ? tr("Resume retainer") : tr("Pause retainer")}
                        </Button>
                      }
                      title={retainer.status === "paused" ? tr("Resume this retainer?") : tr("Pause this retainer?")}
                      description={tr("Pausing stops billing and delivery from the next cycle. The client is notified immediately.")}
                      details={[
                        { label: "Client", value: retainer.client },
                        { label: tr("Monthly value"), value: <MoneyAmount amount={retainer.monthlyValue} currency={retainer.currency} maximumFractionDigits={0} /> },
                      ]}
                      acknowledgement={tr("I understand this changes an active agreement and the client will be told.")}
                      confirmLabel={retainer.status === "paused" ? tr("Resume") : tr("Pause")}
                      onConfirm={() => undefined}
                    />
                    <ConfirmAction
                      trigger={
                        <Button size="sm" variant="outline">
                          {tr("End retainer")}
                        </Button>
                      }
                      title={tr("End this retainer?")}
                      description={tr("Termination closes the agreement at the end of the current paid period. This cannot be undone here.")}
                      details={[
                        { label: "Client", value: retainer.client },
                        { label: tr("Ends after"), value: retainer.renewsAt },
                        { label: tr("Recurring income lost"), value: `${money(retainer.monthlyValue, retainer.currency)} / month` },
                      ]}
                      acknowledgement={tr("I confirm I want to terminate this recurring agreement.")}
                      confirmLabel={tr("End retainer")}
                      onConfirm={() => undefined}
                    />
                  </div>
                </Panel>
              </Section>
            ))}
          </div>
        )}
      </AsyncState>
    </FreelancerShell>
  );
}
