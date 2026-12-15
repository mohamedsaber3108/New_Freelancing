/** Finance overview and ledgers: invoices, payments, payouts, refunds, credits, history. */
import { AsyncState, CardSkeleton } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import { Link } from "@tanstack/react-router";

import { ServerMoney } from "@/design-system/money-amount";
import { MetricGrid, DataTable, Section } from "@/features/org/kit";
import { PlatformSurface, type SurfacePersona } from "@/features/platform/surface";
import { useFinanceOverview, useFinanceRows } from "@/hooks/use-platform";

export type FinanceTab = "invoices" | "payments" | "payouts" | "refunds" | "credits" | "history";

const TABS: { id: FinanceTab; label: string; to: string }[] = [
  { id: "invoices", label: "Invoices", to: "/finance/invoices" },
  { id: "payments", label: "Payments", to: "/finance/payments" },
  { id: "payouts", label: "Payouts", to: "/finance/payouts" },
  { id: "refunds", label: "Refunds", to: "/finance/refunds" },
  { id: "credits", label: "Credits", to: "/finance/credits" },
  { id: "history", label: "History", to: "/finance/history" },
];

function FinanceTabs({ active }: { active?: FinanceTab }) {
  return (
    <nav aria-label="Finance sections" className="flex flex-wrap gap-2">
      <Button size="sm" variant={active ? "outline" : "default"} asChild>
        <Link to="/finance">Overview</Link>
      </Button>
      {TABS.map((tab) => (
        <Button key={tab.id} size="sm" variant={active === tab.id ? "default" : "outline"} asChild>
          <Link to={tab.to}>{tab.label}</Link>
        </Button>
      ))}
    </nav>
  );
}

export function FinanceOverviewView({ persona }: { persona?: SurfacePersona }) {
  const overview = useFinanceOverview();

  return (
    <PlatformSurface
      persona={persona}
      title="Finance"
      description="Balance, escrow, invoices, fees and payouts across every engagement."
    >
      <FinanceTabs />
      <AsyncState query={overview} skeleton={<CardSkeleton rows={4} />}>
        {(data) => (
          <div className="space-y-8">
            <MetricGrid
              items={[
                { label: "Available balance", value: <ServerMoney value={data.balance} currency={data.currency} />, hint: data.currency },
                { label: "Pending / in escrow", value: <ServerMoney value={data.pending} currency={data.currency} /> },
                { label: "Paid to date", value: <ServerMoney value={data.paid} currency={data.currency} /> },
                { label: "Next payout", value: data.nextPayout },
              ]}
            />
            <Section title="Where the money sits">
              <MetricGrid
                items={data.breakdown.map((row) => ({
                  label: row.label,
                  value: <ServerMoney value={row.value} currency={data.currency} />,
                  hint: row.hint,
                }))}
              />
            </Section>
            <Section title="Fees and credits">
              <MetricGrid
                items={[
                  { label: "Platform fees", value: <ServerMoney value={data.fees} currency={data.currency} /> },
                  { label: "Credits available", value: <ServerMoney value={data.credits} currency={data.currency} /> },
                ]}
              />
            </Section>
          </div>
        )}
      </AsyncState>
    </PlatformSurface>
  );
}

const TAB_COPY: Record<FinanceTab, { title: string; description: string }> = {
  invoices: { title: "Invoices", description: "Issued, due and settled invoices." },
  payments: { title: "Payments", description: "Money received into the platform." },
  payouts: { title: "Payouts", description: "Transfers out to your payout method." },
  refunds: { title: "Refunds", description: "Returned funds and their reasons." },
  credits: { title: "Credits", description: "Platform credits applied to your account." },
  history: { title: "History", description: "Every finance event, newest first." },
};

export function FinanceLedgerView({ tab, persona }: { tab: FinanceTab; persona?: SurfacePersona }) {
  const rows = useFinanceRows(tab);
  const copy = TAB_COPY[tab];

  return (
    <PlatformSurface persona={persona} title={copy.title} description={copy.description}>
      <FinanceTabs active={tab} />
      <AsyncState query={rows} skeleton={<CardSkeleton rows={5} />}>
        {(data) => (
          <DataTable
            columns={["Reference", "Counterparty", "Description", "Amount", "Date", "Method"]}
            rows={data.results.map((row) => ({
              id: row.id,
              cells: [
                row.reference,
                row.counterparty,
                row.description,
                <ServerMoney key="amount" value={row.amount} />,
                row.date,
                row.method ?? "—",
              ],
              status: row.status,
            }))}
            emptyLabel={`No ${copy.title.toLowerCase()} yet.`}
          />
        )}
      </AsyncState>
    </PlatformSurface>
  );
}
