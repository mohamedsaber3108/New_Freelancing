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

export const Route = createFileRoute("/freelancer/retainers")({
  head: () =>
    meta("Retainers — USAM freelancer", "Monthly capacity, included deliverables, usage, overages, renewal and pauses."),
  component: RetainersPage,
});

function RetainersPage() {
  const retainers = useRetainers();

  return (
    <FreelancerShell title="Retainers" description="Recurring income with clear limits on what is included.">
      <AsyncState query={retainers} skeleton={<GridSkeleton count={2} />} isEmpty={(d) => d.results.length === 0}>
        {(data) => (
          <div className="space-y-6">
            {data.results.map((retainer) => (
              <Section
                key={retainer.id}
                title={retainer.client}
                description={`${money(retainer.monthlyValue, retainer.currency)} per month`}
                action={<StatusPill status={retainer.status} />}
              >
                <Panel className="space-y-5">
                  <MetricBar
                    label="Hours used this month"
                    value={retainer.hoursUsed}
                    max={retainer.hoursIncluded}
                    hint={`${retainer.hoursUsed}h of ${retainer.hoursIncluded}h`}
                  />

                  <KeyValue
                    items={[
                      { label: "Renews", value: retainer.renewsAt },
                      { label: "Overage rate", value: `${money(retainer.overageRate, retainer.currency)} / hour` },
                      {
                        label: "Overage this month",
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
                    <h3 className="text-sm font-semibold">Included deliverables</h3>
                    <Bullets items={retainer.deliverables} />
                  </div>

                  <div className="flex flex-wrap gap-2">
                    <ConfirmAction
                      trigger={
                        <Button size="sm" variant="outline">
                          {retainer.status === "paused" ? "Resume retainer" : "Pause retainer"}
                        </Button>
                      }
                      title={retainer.status === "paused" ? "Resume this retainer?" : "Pause this retainer?"}
                      description="Pausing stops billing and delivery from the next cycle. The client is notified immediately."
                      details={[
                        { label: "Client", value: retainer.client },
                        { label: "Monthly value", value: <MoneyAmount amount={retainer.monthlyValue} currency={retainer.currency} maximumFractionDigits={0} /> },
                      ]}
                      acknowledgement="I understand this changes an active agreement and the client will be told."
                      confirmLabel={retainer.status === "paused" ? "Resume" : "Pause"}
                      onConfirm={() => undefined}
                    />
                    <ConfirmAction
                      trigger={
                        <Button size="sm" variant="outline">
                          End retainer
                        </Button>
                      }
                      title="End this retainer?"
                      description="Termination closes the agreement at the end of the current paid period. This cannot be undone here."
                      details={[
                        { label: "Client", value: retainer.client },
                        { label: "Ends after", value: retainer.renewsAt },
                        { label: "Recurring income lost", value: `${money(retainer.monthlyValue, retainer.currency)} / month` },
                      ]}
                      acknowledgement="I confirm I want to terminate this recurring agreement."
                      confirmLabel="End retainer"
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
