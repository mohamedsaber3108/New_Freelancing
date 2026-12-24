import { createFileRoute } from "@tanstack/react-router";

import { MoneyAmount } from "@/design-system/money-amount";
import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Panel } from "@/design-system/primitives";
import { ClientControls, NewClientForm } from "@/features/freelancer/crm-forms";
import { Bullets, FreelancerShell, KeyValue, RiskBadge, StatusPill, money } from "@/features/freelancer/kit";
import { useFreelancerClients } from "@/hooks/use-freelancer";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/freelancer/clients")({
  head: () =>
    meta("Clients — USAM freelancer", "Client relationships, lifetime value, satisfaction, risk and payment status."),
  component: ClientsPage,
});

function ClientsPage() {
  const tr = useTr();
  const clients = useFreelancerClients();
  return (
    <FreelancerShell title={tr("Clients")} description={tr("The relationships that make repeat work possible.")}>
      <NewClientForm />
      <AsyncState query={clients} skeleton={<GridSkeleton count={3} />} isEmpty={(d) => d.results.length === 0}>
        {(data) => (
          <div className="grid gap-4 lg:grid-cols-2">
            {data.results.map((client) => (
              <Panel key={client.id} className="space-y-4">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h2 className="text-base font-semibold">{client.name}</h2>
                    <p className="text-sm text-muted-foreground">
                      {client.company}{" · "}{tr("client since")}{" "}{client.since}
                    </p>
                  </div>
                  <div className="flex flex-col items-end gap-1">
                    <RiskBadge risk={client.risk} />
                    <StatusPill status={client.paymentStatus} />
                  </div>
                </div>
                <KeyValue
                  items={[
                    { label: "Projects", value: `${client.projects}` },
                    { label: tr("Lifetime value"), value: <MoneyAmount amount={client.lifetimeValue} currency="USD" maximumFractionDigits={0} /> },
                    { label: tr("Last engagement"), value: client.lastEngagement },
                    { label: "Satisfaction", value: `${client.satisfaction} / 5` },
                  ]}
                />
                <Bullets items={client.notes} />
                <ClientControls client={client} />
              </Panel>
            ))}
          </div>
        )}
      </AsyncState>
    </FreelancerShell>
  );
}
