/** Procurement: purchase request, approval chain, vendor and quote comparison, PO and invoice. */
import { useState } from "react";

import { AsyncState, CardSkeleton } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import { Panel, Text } from "@/design-system/primitives";
import { AIPanel, ConfirmAction, DataTable, KeyValue, OrgShell, Section, StatusPill } from "@/features/org/kit";
import { useProcurement } from "@/hooks/use-org";
import type { OrgPersona } from "@/types/org";
import { useTr } from "@/i18n/provider";

export function ProcurementView({ persona }: { persona: OrgPersona }) {
  const tr = useTr();
  const procurement = useProcurement();
  const [receipt, setReceipt] = useState<string | null>(null);
  const [selected, setSelected] = useState<string | null>(null);

  return (
    <OrgShell
      persona={persona}
      title={tr("Procurement")}
      description={tr("Purchase request, approvals, vendor and quote comparison, purchase order and invoice.")}
    >
      <AsyncState query={procurement} skeleton={<CardSkeleton rows={6} />}>
        {(data) => (
          <div className="space-y-8">
            {receipt ? (
              <Panel variant="muted" className="text-sm">
                {receipt}
              </Panel>
            ) : null}

            <Section title={tr("Purchase request")}>
              <Panel className="space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <Text token="label" className="text-muted-foreground">
                      {data.request.id}
                    </Text>
                    <h2 className="text-lg font-semibold">{tr(data.request.title)}</h2>
                  </div>
                  <StatusPill status={data.request.status} />
                </div>
                <p className="text-sm text-muted-foreground">{data.request.need}</p>
                <KeyValue
                  items={[
                    { label: "Requester", value: data.request.requester },
                    { label: "Department", value: data.request.department },
                    { label: tr("Budget line"), value: data.request.budgetLine },
                    { label: "Amount", value: data.request.amount },
                    { label: "Raised", value: data.request.createdAt },
                  ]}
                />
              </Panel>
            </Section>

            <Section title={tr("Approval chain")} description={tr("Each step is recorded against a named approver.")}>
              <DataTable
                columns={["Step", "Approver", "Date"]}
                rows={data.approvals.map((step) => ({
                  id: step.id,
                  cells: [step.step, step.approver, step.at],
                  status: step.status,
                }))}
              />
            </Section>

            <Section title={tr("Vendor comparison")} description={tr("Performance, risk, compliance and concentration side by side.")}>
              <DataTable
                columns={["Vendor", "Performance", "Risk", "Compliance", "Spend YTD", "Concentration"]}
                rows={data.vendors.map((vendor) => ({
                  id: vendor.id,
                  cells: [
                    vendor.name,
                    vendor.performance,
                    vendor.risk,
                    vendor.compliance,
                    vendor.spendYtd,
                    vendor.concentration,
                  ],
                  status: vendor.risk.toLowerCase() === "low" ? "approved" : "watch",
                }))}
              />
            </Section>

            <Section title={tr("Quote comparison")} description={tr("Selecting a quote is a commercial decision and always confirmed.")}>
              <div className="grid gap-3 lg:grid-cols-3">
                {data.quotes.map((quote) => (
                  <Panel
                    key={quote.id}
                    className={selected === quote.id ? "space-y-3 border-primary/60" : "space-y-3"}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <p className="font-medium">{quote.vendor}</p>
                      {selected === quote.id ? <StatusPill status="selected" /> : null}
                    </div>
                    <p className="text-2xl font-semibold tracking-[-0.02em]">{quote.price}</p>
                    <KeyValue
                      items={[
                        { label: "Timeline", value: quote.timeline },
                        { label: "Payment", value: quote.payment },
                        { label: "Warranty", value: quote.warranty },
                      ]}
                    />
                    <div>
                      <Text token="label">{tr("Includes")}</Text>
                      <ul className="mt-1 space-y-1 text-sm text-muted-foreground">
                        {quote.includes.map((line) => (
                          <li key={line}>• {line}</li>
                        ))}
                      </ul>
                    </div>
                    <div>
                      <Text token="label">{tr("Excludes")}</Text>
                      <ul className="mt-1 space-y-1 text-sm text-muted-foreground">
                        {quote.excludes.map((line) => (
                          <li key={line}>• {line}</li>
                        ))}
                      </ul>
                    </div>
                    <ConfirmAction
                      trigger={<Button size="sm">{tr("Select vendor")}</Button>}
                      title={`${tr("Select")} ${quote.vendor}`}
                      description={tr("Selecting the vendor issues a draft purchase order for final approval.")}
                      details={[
                        { label: "Vendor", value: quote.vendor },
                        { label: "Price", value: quote.price },
                        { label: "Timeline", value: quote.timeline },
                      ]}
                      acknowledgement={tr("I confirm this vendor selection on behalf of my organisation.")}
                      confirmLabel={tr("Select vendor")}
                      onConfirm={() => {
                        setSelected(quote.id);
                        setReceipt(`${quote.vendor} selected. Draft purchase order updated.`);
                      }}
                    />
                  </Panel>
                ))}
              </div>
            </Section>

            <AIPanel title={tr("Sourcing recommendation")}>
              <p className="text-sm">{data.recommendation}</p>
            </AIPanel>

            <Section title={tr("Purchase order")} description={tr("Ready to issue once the final approval clears.")}>
              <Panel className="space-y-3">
                <KeyValue
                  items={[
                    { label: tr("PO number"), value: data.po.number },
                    { label: "Vendor", value: data.po.vendor },
                    { label: "Amount", value: `${data.po.amount} ${data.po.currency}` },
                    { label: "Terms", value: data.po.terms },
                    { label: tr("Cost centre"), value: data.po.costCentre },
                    { label: tr("Delivery by"), value: data.po.deliveryDate },
                  ]}
                />
                <ConfirmAction
                  trigger={<Button>{tr("Issue purchase order")}</Button>}
                  title={tr("Issue the purchase order")}
                  description={tr("Issuing the PO commits the budget and creates a binding order with the vendor.")}
                  details={[
                    { label: "Vendor", value: data.po.vendor },
                    { label: "Amount", value: data.po.amount },
                    { label: "Terms", value: data.po.terms },
                  ]}
                  acknowledgement={`${tr("I authorise committing")} ${data.po.amount} ${tr("to")} ${data.po.vendor}.`}
                  confirmLabel={tr("Issue purchase order")}
                  onConfirm={() => setReceipt(`${data.po.number} issued to ${data.po.vendor}.`)}
                />
              </Panel>
            </Section>

            <Section title={tr("Invoice and payment")}>
              <Panel className="space-y-3">
                <KeyValue
                  items={[
                    { label: "Invoice", value: data.invoice.id },
                    { label: "Milestone", value: data.invoice.milestone },
                    { label: "Amount", value: data.invoice.amount },
                    { label: "Due", value: data.invoice.due },
                  ]}
                />
                <StatusPill status={data.invoice.status} />
                <ConfirmAction
                  trigger={<Button variant="outline">{tr("Approve invoice for payment")}</Button>}
                  title={tr("Approve this invoice")}
                  description={tr("Approval schedules the payment run and cannot be reversed once the run starts.")}
                  details={[
                    { label: "Invoice", value: data.invoice.id },
                    { label: "Amount", value: data.invoice.amount },
                  ]}
                  acknowledgement={`${tr("I approve paying")} ${data.invoice.amount} ${tr("against")} ${data.invoice.id}.`}
                  confirmLabel={tr("Approve payment")}
                  onConfirm={() => setReceipt(`${data.invoice.id} approved for payment.`)}
                />
              </Panel>
            </Section>
          </div>
        )}
      </AsyncState>
    </OrgShell>
  );
}
