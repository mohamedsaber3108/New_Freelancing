/** Disputes: evidence, messages, timeline, resolution and escalation. */
import { useState } from "react";

import { AsyncState, CardSkeleton } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Panel, Text } from "@/design-system/primitives";
import { Bullets, ConfirmAction, KeyValue, OrgShell, Section, StatusPill } from "@/features/org/kit";
import { useDisputes, useOpenDispute } from "@/hooks/use-org";
import type { OrgPersona } from "@/types/org";

export function DisputesView({ persona }: { persona: OrgPersona }) {
  const disputes = useDisputes();
  const open = useOpenDispute();
  const [form, setForm] = useState({ project: "", reason: "" });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [receipt, setReceipt] = useState<string | null>(null);

  const validate = () => {
    const next: Record<string, string> = {};
    if (!form.project.trim()) next['project'] = "Tell us which project this is about.";
    if (form.reason.trim().length < 20) next['reason'] = "Describe what went wrong in at least 20 characters.";
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const submit = () => {
    if (!validate()) return;
    open.mutate(form, {
      onSuccess: (dispute) => {
        setReceipt(`Dispute ${dispute.id} opened. Payments on that project are held while it is reviewed.`);
        setForm({ project: "", reason: "" });
      },
    });
  };

  return (
    <OrgShell
      persona={persona}
      title="Disputes"
      description="Raising a dispute pauses payments and brings a neutral reviewer into the project."
    >
      <div className="space-y-8">
        {receipt ? (
          <Panel variant="muted" className="text-sm">
            {receipt}
          </Panel>
        ) : null}

        <Section title="Open a dispute" description="Use this only after trying to resolve the issue with your provider.">
          <Panel className="space-y-4">
            <div className="space-y-1">
              <Label htmlFor="dispute-project">Project</Label>
              <Input
                id="dispute-project"
                value={form.project}
                onChange={(event) => setForm((prev) => ({ ...prev, project: event.target.value }))}
                aria-invalid={Boolean(errors['project'])}
              />
              {errors['project'] ? <p className="text-xs text-destructive">{errors['project']}</p> : null}
            </div>
            <div className="space-y-1">
              <Label htmlFor="dispute-reason">What went wrong</Label>
              <Textarea
                id="dispute-reason"
                rows={4}
                value={form.reason}
                onChange={(event) => setForm((prev) => ({ ...prev, reason: event.target.value }))}
                aria-invalid={Boolean(errors['reason'])}
              />
              {errors['reason'] ? <p className="text-xs text-destructive">{errors['reason']}</p> : null}
            </div>
            {open.isError ? (
              <p className="text-sm text-destructive">We could not open that dispute. Please try again.</p>
            ) : null}
            <ConfirmAction
              trigger={<Button type="button">Open dispute</Button>}
              title="Open a formal dispute"
              description="Payments and releases on this project are frozen until the dispute is resolved. Both sides are notified."
              details={[
                { label: "Project", value: form.project || "—" },
                { label: "Effect", value: "Payments frozen" },
              ]}
              acknowledgement="I understand this is a formal dispute and freezes payments on this project."
              confirmLabel="Open dispute"
              pending={open.isPending}
              onConfirm={submit}
            />
          </Panel>
        </Section>

        <Section title="Active and past disputes">
          <AsyncState query={disputes} skeleton={<CardSkeleton rows={5} />}>
            {(data) => (
              <div className="space-y-4">
                {data.results.map((dispute) => (
                  <Panel key={dispute.id} className="space-y-4">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <Text token="label" className="text-muted-foreground">
                          {dispute.id}
                        </Text>
                        <p className="font-medium">{dispute.project}</p>
                        <p className="text-sm text-muted-foreground">{dispute.reason}</p>
                      </div>
                      <StatusPill status={dispute.status} />
                    </div>
                    <KeyValue
                      items={[
                        { label: "Opened", value: dispute.openedAt },
                        { label: "Amount in question", value: dispute.amount },
                        { label: "Resolution", value: dispute.resolution },
                      ]}
                    />
                    <div className="grid gap-4 md:grid-cols-2">
                      <div>
                        <Text token="label">Evidence</Text>
                        <Bullets items={dispute.evidence} />
                      </div>
                      <div>
                        <Text token="label">Deliverables in scope</Text>
                        <Bullets items={dispute.deliverables} />
                      </div>
                    </div>
                    <div className="space-y-2">
                      <Text token="label">Messages</Text>
                      {dispute.messages.map((message) => (
                        <div key={message.id} className="rounded-md border border-border/60 p-3">
                          <div className="flex items-center justify-between gap-2">
                            <p className="text-sm font-medium">{message.author}</p>
                            <span className="text-xs text-muted-foreground">{message.at}</span>
                          </div>
                          <p className="text-sm text-muted-foreground">{message.body}</p>
                        </div>
                      ))}
                    </div>
                    <div className="space-y-2">
                      <Text token="label">Timeline</Text>
                      {dispute.timeline.map((entry) => (
                        <div key={entry.id} className="flex gap-3 text-sm">
                          <span className="w-28 shrink-0 text-muted-foreground">{entry.at}</span>
                          <span>
                            <span className="font-medium">{entry.title}</span> — {entry.detail}
                          </span>
                        </div>
                      ))}
                    </div>
                    {dispute.status !== "resolved" ? (
                      <div className="flex flex-wrap gap-2">
                        <ConfirmAction
                          trigger={
                            <Button size="sm" variant="outline">
                              Escalate to mediation
                            </Button>
                          }
                          title={`Escalate ${dispute.id}`}
                          description="A platform mediator reviews all evidence and issues a binding decision."
                          acknowledgement="I accept that the mediator's decision is binding."
                          confirmLabel="Escalate"
                          onConfirm={() => setReceipt(`${dispute.id} escalated to mediation.`)}
                        />
                        <ConfirmAction
                          trigger={<Button size="sm">Accept proposed resolution</Button>}
                          title={`Close ${dispute.id}`}
                          description="Accepting the resolution releases the held funds accordingly and closes the case for good."
                          details={[
                            { label: "Resolution", value: dispute.resolution },
                            { label: "Amount", value: dispute.amount },
                          ]}
                          acknowledgement="I accept this resolution and waive further claims on this matter."
                          confirmLabel="Accept resolution"
                          onConfirm={() => setReceipt(`${dispute.id} closed by agreement.`)}
                        />
                      </div>
                    ) : null}
                  </Panel>
                ))}
              </div>
            )}
          </AsyncState>
        </Section>
      </div>
    </OrgShell>
  );
}
