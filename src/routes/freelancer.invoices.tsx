import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { DataTable } from "@/components/ui/data-table";
import { MoneyAmount } from "@/design-system/money-amount";
import { StatCard } from "@/design-system/primitives";
import { OffPlatformInvoiceForm } from "@/features/freelancer/offplatform-invoice-form";
import { PaymentLinksPanel } from "@/features/freelancer/payment-links";
import { FreelancerShell, StatusPill } from "@/features/freelancer/kit";
import { useInvoices } from "@/hooks/use-freelancer";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/freelancer/invoices")({
  head: () => meta("Invoices — USAM freelancer", "Issued, due, paid and overdue invoices, and payment links for clients without an account."),
  component: InvoicesPage,
});

function InvoicesPage() {
  const tr = useTr();
  const invoices = useInvoices();
  return (
    <FreelancerShell title={tr("Invoices")} description={tr("What has been billed, and what is still owed.")}>
      <OffPlatformInvoiceForm />
      <PaymentLinksPanel />
      <AsyncState query={invoices} skeleton={<GridSkeleton count={3} />} isEmpty={(d) => d.results.length === 0}>
        {(data) => {
          // Totals are per currency: adding EGP to USD would show a wrong number.
          const total = (predicate: (status: string) => boolean) => {
            const byCurrency = new Map<string, number>();
            for (const inv of data.results.filter((i) => predicate(i.status))) {
              byCurrency.set(inv.currency, (byCurrency.get(inv.currency) ?? 0) + inv.amount);
            }
            const entries = byCurrency.size ? [...byCurrency] : [[data.results[0]?.currency ?? "USD", 0] as const];
            return (
              <span className="flex flex-col">
                {entries.map(([currency, amount]) => (
                  <MoneyAmount key={currency} amount={amount} currency={currency} />
                ))}
              </span>
            );
          };
          return (
            <div className="space-y-6">
              <div className="grid gap-4 sm:grid-cols-3">
                <StatCard label={tr("Paid")} value={total((s) => s === "paid")} tone="success" />
                <StatCard label={tr("Awaiting payment")} value={total((s) => s === "sent")} />
                <StatCard label={tr("Overdue")} value={total((s) => s === "overdue")} tone="error" />
              </div>

              <DataTable
                rows={data.results}
                rowId={(invoice) => invoice.id}
                caption={tr("Invoices")}
                columns={[
                  { id: "number", header: "Invoice", value: (i) => i.number, cell: (i) => <span className="font-medium">{i.number}</span> },
                  { id: "client", header: "Client", value: (i) => i.client, cell: (i) => i.client },
                  { id: "project", header: "Project", value: (i) => i.project, cell: (i) => <span className="text-muted-foreground">{i.project}</span> },
                  { id: "issued", header: "Issued", value: (i) => i.issuedAt, cell: (i) => <span className="text-muted-foreground">{i.issuedAt}</span> },
                  { id: "due", header: "Due", value: (i) => i.dueAt, cell: (i) => <span className="text-muted-foreground">{i.dueAt}</span> },
                  {
                    id: "amount",
                    header: "Amount",
                    className: "text-end",
                    value: (i) => i.amount,
                    cell: (i) => (
                      <span className="font-medium">
                        <MoneyAmount amount={i.amount} currency={i.currency} />
                      </span>
                    ),
                  },
                  { id: "status", header: "Status", className: "text-end", value: (i) => i.status, cell: (i) => <StatusPill status={i.status} /> },
                ]}
              />
            </div>
          );
        }}
      </AsyncState>
    </FreelancerShell>
  );
}
