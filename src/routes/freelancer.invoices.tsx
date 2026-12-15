import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import { MoneyAmount } from "@/design-system/money-amount";
import { Panel, StatCard } from "@/design-system/primitives";
import { ConfirmAction, FreelancerShell, StatusPill, money } from "@/features/freelancer/kit";
import { useInvoices } from "@/hooks/use-freelancer";

export const Route = createFileRoute("/freelancer/invoices")({
  head: () => meta("Invoices — USAM freelancer", "Issued, due, paid and overdue invoices with reminders you control."),
  component: InvoicesPage,
});

function InvoicesPage() {
  const invoices = useInvoices();
  return (
    <FreelancerShell title="Invoices" description="What has been billed, and what is still owed.">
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
                <StatCard label="Paid" value={total((s) => s === "paid")} tone="success" />
                <StatCard label="Awaiting payment" value={total((s) => s === "sent")} />
                <StatCard label="Overdue" value={total((s) => s === "overdue")} tone="error" />
              </div>

              <Panel className="overflow-x-auto">
                <table className="w-full min-w-[44rem] text-sm">
                  <thead>
                    <tr className="border-b border-border text-start text-xs uppercase tracking-[0.08em] text-muted-foreground">
                      <th scope="col" className="py-2 text-start">Invoice</th>
                      <th scope="col" className="py-2 text-start">Client</th>
                      <th scope="col" className="py-2 text-start">Project</th>
                      <th scope="col" className="py-2 text-start">Issued</th>
                      <th scope="col" className="py-2 text-start">Due</th>
                      <th scope="col" className="py-2 text-end">Amount</th>
                      <th scope="col" className="py-2 text-end">Status</th>
                      <th scope="col" className="py-2 text-end">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {data.results.map((invoice) => (
                      <tr key={invoice.id}>
                        <td className="py-3 font-medium">{invoice.number}</td>
                        <td className="py-3">{invoice.client}</td>
                        <td className="py-3 text-muted-foreground">{invoice.project}</td>
                        <td className="py-3 text-muted-foreground">{invoice.issuedAt}</td>
                        <td className="py-3 text-muted-foreground">{invoice.dueAt}</td>
                        <td className="py-3 text-end font-medium"><MoneyAmount amount={invoice.amount} currency={invoice.currency} /></td>
                        <td className="py-3 text-end">
                          <StatusPill status={invoice.status} />
                        </td>
                        <td className="py-3 text-end">
                          {invoice.status === "paid" ? (
                            <span className="text-xs text-muted-foreground">Settled</span>
                          ) : (
                            <ConfirmAction
                              trigger={
                                <Button size="sm" variant="outline">
                                  Send reminder
                                </Button>
                              }
                              title="Send a payment reminder"
                              description="The client receives an email about this invoice. Reminders are visible in the client's record."
                              details={[
                                { label: "Invoice", value: invoice.number },
                                { label: "Client", value: invoice.client },
                                { label: "Amount", value: money(invoice.amount, invoice.currency) },
                              ]}
                              acknowledgement="I want this client to receive a payment reminder now."
                              confirmLabel="Send reminder"
                              onConfirm={() => undefined}
                            />
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </Panel>
            </div>
          );
        }}
      </AsyncState>
    </FreelancerShell>
  );
}
