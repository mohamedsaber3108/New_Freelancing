import { createFileRoute, Link } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import { Panel, StatCard } from "@/design-system/primitives";
import { ConfirmAction, FreelancerShell, Section, StatusPill, money } from "@/features/freelancer/kit";
import { useEarnings } from "@/hooks/use-freelancer";

export const Route = createFileRoute("/freelancer/earnings")({
  head: () =>
    meta("Earnings — Ovria freelancer", "Revenue, pending, available, paid, fees, payouts, invoices and tax notes."),
  component: EarningsPage,
});

function EarningsPage() {
  const earnings = useEarnings();
  return (
    <FreelancerShell
      title="Earnings"
      description="Where your money is, and when it lands."
      actions={
        <Button asChild size="sm" variant="outline">
          <Link to="/freelancer/invoices">Invoices</Link>
        </Button>
      }
    >
      <AsyncState query={earnings} skeleton={<GridSkeleton count={4} />}>
        {(data) => (
          <div className="space-y-8">
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
              <StatCard label="Revenue" value={money(data.totals.revenue, data.currency)} />
              <StatCard label="Pending" value={money(data.totals.pending, data.currency)} tone="warning" />
              <StatCard label="Available" value={money(data.totals.available, data.currency)} tone="success" />
              <StatCard label="Paid out" value={money(data.totals.paid, data.currency)} />
              <StatCard label="Platform fees" value={money(data.totals.fees, data.currency)} />
            </div>

            <Section title="Month by month" description="Gross, fees and what actually reached you.">
              <Panel className="space-y-3">
                {data.byMonth.map((row) => {
                  const max = Math.max(...data.byMonth.map((item) => item.gross));
                  return (
                    <div key={row.month} className="space-y-1">
                      <div className="flex justify-between text-xs text-muted-foreground">
                        <span>{row.month}</span>
                        <span>
                          {money(row.gross, data.currency)} gross · {money(row.fees, data.currency)} fees ·{" "}
                          {money(row.net, data.currency)} net
                        </span>
                      </div>
                      <div className="h-2.5 overflow-hidden rounded-full bg-muted">
                        <div className="h-full rounded-full bg-primary" style={{ width: `${(row.net / max) * 100}%` }} />
                      </div>
                    </div>
                  );
                })}
              </Panel>
            </Section>

            <Section
              title="Payouts"
              description="Withdrawals move real money, so every one asks you to confirm first."
              action={
                <ConfirmAction
                  trigger={<Button size="sm">Withdraw available balance</Button>}
                  title="Withdraw your available balance"
                  description="Funds leave your Ovria balance and go to your payout method. This cannot be reversed once processed."
                  details={[
                    { label: "Amount", value: money(data.totals.available, data.currency) },
                    { label: "Method", value: "Your default payout method" },
                    { label: "Arrival", value: "2–3 business days" },
                  ]}
                  acknowledgement="I confirm I want to withdraw this amount to my payout method."
                  confirmLabel="Withdraw funds"
                  onConfirm={() => undefined}
                />
              }
            >
              <Panel>
                <ul className="divide-y divide-border">
                  {data.payouts.map((payout) => (
                    <li key={payout.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                      <span className="font-medium">{money(payout.amount, data.currency)}</span>
                      <span className="text-muted-foreground">{payout.method}</span>
                      <span className="text-muted-foreground">{payout.at}</span>
                      <StatusPill status={payout.status} />
                    </li>
                  ))}
                </ul>
              </Panel>
            </Section>

            <Section title="Invoices">
              <Panel>
                <ul className="divide-y divide-border">
                  {data.invoices.map((invoice) => (
                    <li key={invoice.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                      <span className="font-medium">{invoice.number}</span>
                      <span className="text-muted-foreground">{invoice.client}</span>
                      <span>{money(invoice.amount, invoice.currency)}</span>
                      <StatusPill status={invoice.status} />
                    </li>
                  ))}
                </ul>
              </Panel>
            </Section>

            <Panel variant="muted" className="text-sm text-muted-foreground">
              {data.taxNote}
            </Panel>
          </div>
        )}
      </AsyncState>
    </FreelancerShell>
  );
}
