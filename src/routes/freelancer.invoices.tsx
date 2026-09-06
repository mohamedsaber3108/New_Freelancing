import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import { Panel, StatCard } from "@/design-system/primitives";
import { ConfirmAction, FreelancerShell, StatusPill, money } from "@/features/freelancer/kit";
import { useInvoices } from "@/hooks/use-freelancer";

export const Route = createFileRoute("/freelancer/invoices")({
  head: () => meta("Invoices — Ovria freelancer", "Issued, due, paid and overdue invoices with reminders you control."),
  component: InvoicesPage,
});

function InvoicesPage() {
  const invoices = useInvoices();
  return (
    <FreelancerShell title="Invoices" description="What has been billed, and what is still owed.">
      <AsyncState query={invoices} skeleton={<GridSkeleton count={3} />} isEmpty={(d) => d.results.length === 0}>
        {(data) => {
          const sum = (predicate: (status: string) => boolean) =>
            data.results.filter((inv) => predicate(inv.status)).reduce((total, inv) => total + inv.amount, 0);
          return (
            <div className="space-y-6">
              <div className="grid gap-4 sm:grid-cols-3">
                <StatCard label="Paid" value={money(sum((s) => s === "paid"))} tone="success" />
                <StatCard label="Awaiting payment" value={money(sum((s) => s === "sent"))} />
                <StatCard label="Overdue" value={money(sum((s) => s === "overdue"))} tone="error" />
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
                        <td className="py-3 text-end font-medium">{money(invoice.amount, invoice.currency)}</td>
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
