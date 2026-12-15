import { createFileRoute, Link } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import { MoneyAmount } from "@/design-system/money-amount";
import { Panel, StatCard } from "@/design-system/primitives";
import { ConfirmAction, FreelancerShell, Section, StatusPill, money } from "@/features/freelancer/kit";
import { useEarnings } from "@/hooks/use-freelancer";

export const Route = createFileRoute("/freelancer/earnings")({
  head: () =>
    meta("Earnings — USAM freelancer", "Revenue, pending, available, paid, fees, payouts, invoices and tax notes."),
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
              <StatCard label="Revenue" value={<MoneyAmount amount={data.totals.revenue} currency={data.currency} />} />
              <StatCard label="Pending" value={<MoneyAmount amount={data.totals.pending} currency={data.currency} />} tone="warning" />
              <StatCard label="Available" value={<MoneyAmount amount={data.totals.available} currency={data.currency} />} tone="success" />
              <StatCard label="Paid out" value={<MoneyAmount amount={data.totals.paid} currency={data.currency} />} />
              <StatCard label="Platform fees" value={<MoneyAmount amount={data.totals.fees} currency={data.currency} />} />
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
                          <MoneyAmount amount={row.gross} currency={data.currency} /> gross · <MoneyAmount amount={row.fees} currency={data.currency} /> fees ·{" "}
                          <MoneyAmount amount={row.net} currency={data.currency} /> net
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
                  description="Funds leave your USAM balance and go to your payout method. This cannot be reversed once processed."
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
                      <span className="font-medium"><MoneyAmount amount={payout.amount} currency={data.currency} /></span>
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
                      <span><MoneyAmount amount={invoice.amount} currency={invoice.currency} /></span>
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
