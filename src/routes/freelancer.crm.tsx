import { MoneyAmount } from "@/design-system/money-amount";
import { createFileRoute, Link } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import { Panel, StatCard } from "@/design-system/primitives";
import { LeadControls, NewLeadForm } from "@/features/freelancer/crm-forms";
import { Bullets, FreelancerShell, Section, StatusPill, money } from "@/features/freelancer/kit";
import { useFreelancerClients, useInvoices, useFreelancerProjects, useLeads } from "@/hooks/use-freelancer";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/freelancer/crm")({
  head: () =>
    meta(
      "CRM — USAM freelancer",
      "Leads, clients, follow-ups, projects, contracts, invoices, payment status and notes in one pipeline.",
    ),
  component: CrmPage,
});

const stages = ["new", "qualified", "proposal", "negotiation", "won", "lost"] as const;

function CrmPage() {
  const tr = useTr();
  const leads = useLeads();
  const clients = useFreelancerClients();
  const projects = useFreelancerProjects();
  const invoices = useInvoices();

  return (
    <FreelancerShell
      title={tr("CRM")}
      description={tr("Your pipeline from first conversation to paid invoice.")}
      actions={
        <Button asChild size="sm" variant="outline">
          <Link to="/freelancer/clients">{tr("Client list")}</Link>
        </Button>
      }
    >
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <AsyncState query={leads} skeleton={<GridSkeleton count={1} />}>
          {(data) => (
            <StatCard
              label={tr("Open leads")}
              value={`${data.results.filter((lead) => !["won", "lost"].includes(lead.stage)).length}`}
            />
          )}
        </AsyncState>
        <AsyncState query={clients} skeleton={<GridSkeleton count={1} />}>
          {(data) => <StatCard label={tr("Clients")} value={`${data.results.length}`} />}
        </AsyncState>
        <AsyncState query={projects} skeleton={<GridSkeleton count={1} />}>
          {(data) => <StatCard label={tr("Active projects")} value={`${data.results.length}`} />}
        </AsyncState>
        <AsyncState query={invoices} skeleton={<GridSkeleton count={1} />}>
          {(data) => (
            <StatCard
              label={tr("Awaiting payment")}
              value={<MoneyAmount amount={data.results.filter((inv) => inv.status !== "paid").reduce((sum, inv) => sum + inv.amount, 0)} currency="USD" maximumFractionDigits={0} />}
              tone="warning"
            />
          )}
        </AsyncState>
      </div>

      <NewLeadForm />

      <Section title={tr("Pipeline")} description={tr("Drag-free and honest: every lead has one next step.")}>
        <AsyncState
          query={leads}
          skeleton={<GridSkeleton count={3} />}
          isEmpty={(d) => d.results.length === 0}
        >
          {(data) => (
            <div className="grid gap-4 md:grid-cols-3 xl:grid-cols-6">
              {stages.map((stage) => {
                const items = data.results.filter((lead) => lead.stage === stage);
                return (
                  <div key={stage} className="space-y-3">
                    <div className="flex items-center justify-between">
                      <h3 className="text-sm font-semibold capitalize">{tr(stage)}</h3>
                      <span className="text-xs text-muted-foreground">{items.length}</span>
                    </div>
                    {items.length === 0 ? (
                      <p className="rounded-lg border border-dashed border-border p-3 text-xs text-muted-foreground">
                        {tr("Nothing here.")}
                      </p>
                    ) : (
                      items.map((lead) => (
                        <Panel key={lead.id} padding="sm" className="space-y-2">
                          <p className="text-sm font-medium">{lead.name}</p>
                          <p className="text-xs text-muted-foreground">{lead.company}</p>
                          <p className="text-sm font-semibold"><MoneyAmount amount={lead.value} currency={"USD"} maximumFractionDigits={0} /></p>
                          <p className="text-xs text-muted-foreground">
                            {tr("Next")}{": "}{lead.nextStep} · {lead.nextStepAt}
                          </p>
                          <Bullets items={lead.notes.slice(-2)} />
                          <LeadControls lead={lead} />
                        </Panel>
                      ))
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </AsyncState>
      </Section>

      <Section title={tr("Follow-ups due")} description={tr("Sorted by what goes cold first.")}>
        <AsyncState query={leads} skeleton={<GridSkeleton count={2} />}>
          {(data) => (
            <Panel>
              <ul className="divide-y divide-border">
                {data.results.map((lead) => (
                  <li key={lead.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                    <span className="font-medium">{lead.name}</span>
                    <span className="text-muted-foreground">{lead.nextStep}</span>
                    <span className="text-muted-foreground">{lead.nextStepAt}</span>
                    <StatusPill status={lead.stage} />
                  </li>
                ))}
              </ul>
            </Panel>
          )}
        </AsyncState>
      </Section>

      <Section title={tr("Invoices and payment status")}>
        <AsyncState query={invoices} skeleton={<GridSkeleton count={2} />}>
          {(data) => (
            <Panel>
              <ul className="divide-y divide-border">
                {data.results.map((invoice) => (
                  <li key={invoice.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                    <span className="font-medium">{invoice.number}</span>
                    <span className="text-muted-foreground">{invoice.client}</span>
                    <span><MoneyAmount amount={invoice.amount} currency={invoice.currency} maximumFractionDigits={0} /></span>
                    <span className="text-muted-foreground">{tr("Due")}{" "}{invoice.dueAt}</span>
                    <StatusPill status={invoice.status} />
                  </li>
                ))}
              </ul>
            </Panel>
          )}
        </AsyncState>
      </Section>
    </FreelancerShell>
  );
}
