/** Contracts list and contract detail across every lifecycle status. */
import { Link } from "@tanstack/react-router";
import { useState } from "react";

import { AsyncState, CardSkeleton, EmptyState } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Panel, Text } from "@/design-system/primitives";
import { Bullets, ConfirmAction, DataTable, KeyValue, Section, StatusPill } from "@/features/org/kit";
import { PlatformSurface, type SurfacePersona } from "@/features/platform/surface";
import { useContract, useContracts } from "@/hooks/use-platform";
import type { ContractStatus } from "@/types/platform";
import { useTr } from "@/i18n/provider";

const STATUSES: (ContractStatus | "all")[] = [
  "all",
  "draft",
  "review",
  "sent",
  "signed",
  "active",
  "completed",
  "cancelled",
  "expired",
];

export function ContractsView({ persona }: { persona?: SurfacePersona }) {
  const tr = useTr();
  const contracts = useContracts();
  const [status, setStatus] = useState<ContractStatus | "all">("all");

  return (
    <PlatformSurface
      persona={persona}
      title={tr("Contracts")}
      description={tr("Every agreement, from first draft to completion — with scope, milestones and signatures.")}
    >
      <div className="flex flex-wrap gap-2">
        {STATUSES.map((option) => (
          <Button
            key={option}
            size="sm"
            variant={status === option ? "default" : "outline"}
            onClick={() => setStatus(option)}
            aria-pressed={status === option}
            className="capitalize"
          >
            {tr(option)}
          </Button>
        ))}
      </div>

      <AsyncState query={contracts} skeleton={<CardSkeleton rows={5} />}>
        {(data) => {
          const rows = data.results.filter((item) => status === "all" || item.status === status);
          if (!rows.length) {
            return <EmptyState title={tr("No contracts with that status")} body={tr("Pick another status to keep looking.")} />;
          }
          return (
            <div className="grid gap-3">
              {rows.map((contract) => (
                <Panel key={contract.id} className="flex flex-wrap items-start justify-between gap-4">
                  <div className="min-w-0 space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="font-medium" data-user-content>{contract.title}</p>
                      <StatusPill status={contract.status} />
                      <Badge variant="outline">{tr(contract.type)}</Badge>
                    </div>
                    <p className="text-sm text-muted-foreground">
                      {contract.counterparty} · {contract.value} · {contract.startsAt} → {contract.endsAt}
                    </p>
                    <p className="text-xs text-muted-foreground">{tr("Updated")}{" "}{contract.updatedAt}</p>
                  </div>
                  <Button size="sm" variant="outline" asChild>
                    <Link to="/contracts/$contractId" params={{ contractId: contract.id }}>
                      {tr("Open contract")}
                    </Link>
                  </Button>
                </Panel>
              ))}
            </div>
          );
        }}
      </AsyncState>
    </PlatformSurface>
  );
}

export function ContractDetailView({
  contractId,
  persona,
}: {
  contractId: string;
  persona?: SurfacePersona;
}) {
  const tr = useTr();
  const contract = useContract(contractId);
  const [signed, setSigned] = useState(false);

  return (
    <PlatformSurface
      persona={persona}
      title={tr("Contract")}
      description={tr("Read the full agreement before taking any contractual action.")}
    >
      <AsyncState query={contract} skeleton={<CardSkeleton rows={6} />}>
        {(data) => (
          <div className="space-y-8">
            <Panel className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-xl font-semibold">{tr(data.title)}</h2>
                <StatusPill status={signed ? "signed" : data.status} />
              </div>
              <KeyValue
                items={[
                  { label: "Counterparty", value: data.counterparty },
                  { label: "Type", value: data.type },
                  { label: "Value", value: data.value },
                  { label: "Period", value: `${data.startsAt} → ${data.endsAt}` },
                ]}
              />
            </Panel>

            <Section title={tr("Scope of work")}>
              <Panel>
                <Bullets items={data.scope} />
              </Panel>
            </Section>

            <Section title={tr("Milestones and payments")}>
              <DataTable
                columns={["Milestone", "Amount", "Due"]}
                rows={data.milestones.map((milestone) => ({
                  id: milestone.id,
                  cells: [milestone.name, milestone.amount, milestone.due],
                  status: milestone.status,
                }))}
              />
            </Section>

            <Section title={tr("Terms")}>
              <Panel>
                <KeyValue items={data.terms.map((term) => ({ label: term.label, value: term.value }))} />
              </Panel>
            </Section>

            <Section title={tr("Signatures")}>
              <DataTable
                columns={["Party", "Name", "Signed"]}
                rows={data.signatures.map((signature) => ({
                  id: signature.party,
                  cells: [signature.party, signature.name, signature.at || "—"],
                  status: signature.status,
                }))}
              />
            </Section>

            <Section title={tr("Documents")}>
              <DataTable
                columns={["Document", "Added"]}
                rows={data.documents.map((doc) => ({ id: doc.id, cells: [doc.name, doc.at] }))}
              />
            </Section>

            <Panel variant="muted" className="space-y-3">
              <Text token="label">{tr("Contractual action")}</Text>
              <p className="text-sm text-muted-foreground">
                {tr("Signing creates a binding agreement and authorises the payment schedule above.")}
              </p>
              {signed ? (
                <p className="text-sm font-medium text-success">
                  {tr("You signed this contract. A copy was added to your documents.")}
                </p>
              ) : (
                <ConfirmAction
                  trigger={<Button>{tr("Review and sign")}</Button>}
                  title={tr("Sign this contract")}
                  description={tr("This is a binding commitment. Read the scope, milestones and terms before signing.")}
                  details={[
                    { label: "Contract", value: data.title },
                    { label: "Counterparty", value: data.counterparty },
                    { label: tr("Total value"), value: data.value },
                    { label: "Period", value: `${data.startsAt} → ${data.endsAt}` },
                  ]}
                  acknowledgement={tr("I have read the full contract and agree to be bound by it.")}
                  confirmLabel={tr("Sign contract")}
                  onConfirm={() => setSigned(true)}
                />
              )}
            </Panel>
          </div>
        )}
      </AsyncState>
    </PlatformSurface>
  );
}
