/** Business/client request detail: problem, AI clarification, budget, approval, routes, quotes, matches. */
import { useState } from "react";

import { AsyncState, CardSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { Textarea } from "@/components/ui/textarea";
import { Panel, Text } from "@/design-system/primitives";
import { ConfirmAction, KeyValue, OrgShell, RiskBadge, Section, StatusPill } from "@/features/org/kit";
import { ProposalsPanel } from "@/features/org/proposals-panel";
import { useAnswerClarification, useOrgRequest } from "@/hooks/use-org";
import type { OrgPersona } from "@/types/org";

export function RequestDetail({ persona, id }: { persona: OrgPersona; id: string }) {
  const request = useOrgRequest(id);
  const answer = useAnswerClarification(id);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [decision, setDecision] = useState<string | null>(null);

  return (
    <OrgShell persona={persona} title={`Request ${id}`} description="Problem, clarification, routing, quotes and matches.">
      <AsyncState query={request} skeleton={<CardSkeleton rows={6} />}>
        {(data) => (
          <div className="space-y-8">
            {decision ? (
              <Panel variant="muted" className="text-sm">
                {decision}
              </Panel>
            ) : null}

            <Panel className="space-y-3">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <Text token="label" className="text-muted-foreground">
                    {data.reference}
                  </Text>
                  <h2 className="text-xl font-semibold tracking-[-0.01em]">{data.title}</h2>
                </div>
                <StatusPill status={data.status} />
              </div>
              <p className="text-sm text-muted-foreground">{data.problem}</p>
              <KeyValue
                items={[
                  { label: "Budget", value: data.budget },
                  { label: "Timeline", value: data.timeline },
                  { label: "Owner", value: data.owner },
                  { label: "Created", value: data.createdAt },
                ]}
              />
            </Panel>

            <Section title="Approval" description="Spend cannot be committed until this clears.">
              <Panel className="space-y-3">
                <div className="flex flex-wrap items-center gap-3">
                  <StatusPill status={data.approval.status} />
                  <span className="text-sm text-muted-foreground">
                    {data.approval.required ? `Approver: ${data.approval.approver}` : "No approval required"}
                  </span>
                </div>
                <p className="text-sm text-muted-foreground">{data.approval.note}</p>
                {data.approval.status === "pending" ? (
                  <ConfirmAction
                    trigger={<Button variant="outline">Send approval reminder</Button>}
                    title="Send an approval reminder"
                    description="The approver receives an email and an in-app notification with the full request."
                    acknowledgement="I want to notify the approver now."
                    confirmLabel="Send reminder"
                    onConfirm={() => setDecision("Reminder sent to " + data.approval.approver + ".")}
                  />
                ) : null}
              </Panel>
            </Section>

            <Section title="AI clarification" description="Scope stays ambiguous until these are answered.">
              <div className="space-y-3">
                {data.clarifications.map((item) => (
                  <Panel key={item.id} className="space-y-2">
                    <p className="text-sm font-medium">{item.question}</p>
                    {item.answer ? (
                      <p className="text-sm text-muted-foreground">{item.answer}</p>
                    ) : (
                      <form
                        className="space-y-2"
                        onSubmit={(event) => {
                          event.preventDefault();
                          const value = (drafts[item.id] ?? "").trim();
                          if (value.length < 4) {
                            setErrors((prev) => ({ ...prev, [item.id]: "Please give at least a short answer." }));
                            return;
                          }
                          setErrors((prev) => ({ ...prev, [item.id]: "" }));
                          answer.mutate({ id, questionId: item.id, answer: value });
                        }}
                      >
                        <Textarea
                          value={drafts[item.id] ?? ""}
                          onChange={(event) => setDrafts((prev) => ({ ...prev, [item.id]: event.target.value }))}
                          placeholder="Answer in your own words"
                          aria-label={item.question}
                          aria-invalid={Boolean(errors[item.id])}
                        />
                        {errors[item.id] ? <p className="text-sm text-error">{errors[item.id]}</p> : null}
                        <Button type="submit" size="sm" disabled={answer.isPending}>
                          {answer.isPending ? "Saving…" : "Save answer"}
                        </Button>
                      </form>
                    )}
                  </Panel>
                ))}
                {answer.isError ? (
                  <Panel variant="muted" className="text-sm text-error">
                    We could not save that answer.{" "}
                    <Button type="button" variant="link" className="h-auto p-0 align-baseline text-inherit underline" onClick={() => answer.reset()}>
                      Try again
                    </Button>
                  </Panel>
                ) : null}
              </div>
            </Section>

            <Section title="Recommended routes" description="The shape of the work, ranked by fit.">
              <div className="grid gap-3 md:grid-cols-3">
                {data.recommendedRoutes.map((route) => (
                  <Panel key={route.id} className="space-y-2">
                    <div className="flex items-center justify-between gap-2">
                      <p className="font-medium">{route.label}</p>
                      <Badge variant="secondary">{Math.round(route.fit * 100)}% fit</Badge>
                    </div>
                    <p className="text-sm text-muted-foreground">{route.rationale}</p>
                    <p className="text-sm font-medium">{route.price}</p>
                  </Panel>
                ))}
              </div>
            </Section>

            <Section title="Quotes" description="Accepting a quote starts contracting — it is never a one-click action.">
              <div className="grid gap-3 md:grid-cols-2">
                {data.quotes.map((quote) => (
                  <Panel key={quote.id} className="space-y-2">
                    <div className="flex items-center justify-between gap-2">
                      <p className="font-medium">{quote.provider}</p>
                      <RiskBadge risk={quote.risk} />
                    </div>
                    <p className="text-sm">
                      {quote.price} · {quote.timeline}
                    </p>
                    <ul className="space-y-1 text-sm text-muted-foreground">
                      {quote.includes.map((line) => (
                        <li key={line}>• {line}</li>
                      ))}
                    </ul>
                    <ConfirmAction
                      trigger={<Button size="sm">Select this quote</Button>}
                      title={`Select the quote from ${quote.provider}`}
                      description="Selecting moves this request into contracting. Nothing is charged until you fund the first milestone."
                      details={[
                        { label: "Provider", value: quote.provider },
                        { label: "Price", value: quote.price },
                        { label: "Timeline", value: quote.timeline },
                      ]}
                      acknowledgement="I understand this starts contract preparation with this provider."
                      confirmLabel="Select quote"
                      onConfirm={() => setDecision(`Quote from ${quote.provider} selected. Contracting has started.`)}
                    />
                  </Panel>
                ))}
              </div>
            </Section>

            <Section title="Matches" description="Availability-checked providers with reasoning.">
              <div className="space-y-3">
                {data.matches.map((match) => (
                  <Panel key={match.id} className="space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <p className="font-medium">{match.name}</p>
                        <p className="text-sm text-muted-foreground">
                          {match.type} · {match.rate}
                        </p>
                      </div>
                      <Badge variant="secondary">{match.score}% fit</Badge>
                    </div>
                    <Progress value={match.score} />
                    <ul className="space-y-1 text-sm text-muted-foreground">
                      {match.why.map((line) => (
                        <li key={line}>• {line}</li>
                      ))}
                    </ul>
                  </Panel>
                ))}
              </div>
            </Section>

            <ProposalsPanel requestId={id} />

            <Section title="Activity">
              <Panel>
                <ol className="space-y-3">
                  {data.activity.map((item) => (
                    <li key={item.id}>
                      <p className="text-sm font-medium">{item.title}</p>
                      <p className="text-xs text-muted-foreground">
                        {item.at} — {item.detail}
                      </p>
                    </li>
                  ))}
                </ol>
              </Panel>
            </Section>
          </div>
        )}
      </AsyncState>
    </OrgShell>
  );
}
