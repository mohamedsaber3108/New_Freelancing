/** Integrations directory: connect, disconnect and review data access per category. */
import { useState } from "react";

import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Panel, Text } from "@/design-system/primitives";
import { ConfirmAction, OrgShell, StatusPill } from "@/features/org/kit";
import { useIntegrations, useToggleIntegration } from "@/hooks/use-org";
import type { Integration, OrgPersona } from "@/types/org";
import { useTr } from "@/i18n/provider";

export function IntegrationsView({ persona }: { persona: OrgPersona }) {
  const tr = useTr();
  const integrations = useIntegrations();
  const toggle = useToggleIntegration();
  const [receipt, setReceipt] = useState<string | null>(null);

  const grouped = (items: Integration[]) =>
    items.reduce<Record<string, Integration[]>>((acc, item) => {
      acc[item.category] = [...(acc[item.category] ?? []), item];
      return acc;
    }, {});

  return (
    <OrgShell
      persona={persona}
      title={tr("Integrations")}
      description={tr("Connect the tools your teams already use. Every connection states what data it can reach.")}
    >
      <div className="space-y-8">
        {receipt ? (
          <Panel variant="muted" className="text-sm">
            {receipt}
          </Panel>
        ) : null}
        {toggle.isError ? (
          <Panel variant="muted" className="text-sm text-destructive">
            {tr("That change did not go through. Try again in a moment.")}
          </Panel>
        ) : null}

        <AsyncState query={integrations} skeleton={<GridSkeleton count={6} />}>
          {(data) => (
            <div className="space-y-8">
              {Object.entries(grouped(data.results)).map(([category, items]) => (
                <section key={category} className="space-y-3">
                  <Text token="label" className="uppercase tracking-[0.12em] text-muted-foreground">
                    {tr(category.replace(/_/g, " "))}
                  </Text>
                  <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
                    {items.map((integration) => {
                      const connected = integration.status === "connected";
                      return (
                        <Panel key={integration.id} className="flex h-full flex-col justify-between gap-3">
                          <div className="space-y-2">
                            <div className="flex items-start justify-between gap-2">
                              <p className="font-medium">{integration.name}</p>
                              <StatusPill status={integration.status} />
                            </div>
                            <p className="text-sm text-muted-foreground">{tr(integration.description)}</p>
                            {integration.owner ? (
                              <Badge variant="outline">{tr("Owner")}{": "}{integration.owner}</Badge>
                            ) : null}
                            {integration.connectedAt ? (
                              <p className="text-xs text-muted-foreground">{tr("Connected")}{" "}{integration.connectedAt}</p>
                            ) : null}
                          </div>
                          <ConfirmAction
                            trigger={
                              <Button size="sm" variant={connected ? "outline" : "default"}>
                                {connected ? tr("Disconnect") : tr("Connect")}
                              </Button>
                            }
                            title={connected ? `${tr("Disconnect")} ${integration.name}` : `${tr("Connect")} ${integration.name}`}
                            description={
                              connected
                                ? tr("Existing synced data stays, but no new data will move between the two systems.")
                                : tr("This grants the tool access to the data described above for everyone in this workspace.")
                            }
                            details={[
                              { label: "Category", value: tr(integration.category.replace(/_/g, " ")) },
                              { label: "Scope", value: "Workspace-wide" },
                            ]}
                            acknowledgement={
                              connected
                                ? `${tr("I want to stop syncing with")} ${integration.name}.`
                                : `${tr("I authorise")} ${integration.name} ${tr("to access this workspace's data.")}`
                            }
                            confirmLabel={connected ? tr("Disconnect") : tr("Connect")}
                            pending={toggle.isPending}
                            onConfirm={() =>
                              toggle.mutate(
                                { id: integration.id },
                                {
                                  onSuccess: (updated) =>
                                    setReceipt(
                                      `${updated.name} is now ${updated.status === "connected" ? "connected" : "disconnected"}.`,
                                    ),
                                },
                              )
                            }
                          />
                        </Panel>
                      );
                    })}
                  </div>
                </section>
              ))}
            </div>
          )}
        </AsyncState>
      </div>
    </OrgShell>
  );
}
