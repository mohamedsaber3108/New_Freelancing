import { MoneyAmount } from "@/design-system/money-amount";
import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Panel, StatCard } from "@/design-system/primitives";
import {
  EMPTY_EXECUTION,
  useProjectExecutionStore,
  type StatusUpdate,
} from "@/stores/project-execution-store";
import {
  Bullets,
  ConfirmAction,
  FreelancerShell,
  KeyValue,
  MetricBar,
  Section,
  StatusPill,
  money,
} from "@/features/freelancer/kit";
import { WorkspacePanel } from "@/features/workspace/workspace-panel";
import { useFreelancerProject } from "@/hooks/use-freelancer";
import { useI18n } from "@/i18n/provider";
import { wsFor } from "@/i18n/workspace";

export const Route = createFileRoute("/freelancer/projects/$id")({
  head: () =>
    meta("Project — USAM freelancer", "Milestones, deliverables, risks, outcome targets and activity for this project."),
  component: ProjectDetailPage,
});

const UPDATE_STATES: StatusUpdate["state"][] = ["on_track", "at_risk", "blocked", "completed"];

function ProjectDetailPage() {
  const { id } = Route.useParams();
  const project = useFreelancerProject(id);
  const { locale } = useI18n();
  const execution = useProjectExecutionStore((state) => state.byProject[id] ?? EMPTY_EXECUTION);
  const postUpdate = useProjectExecutionStore((state) => state.postUpdate);
  const [draft, setDraft] = useState("");
  const [updateState, setUpdateState] = useState<StatusUpdate["state"]>("on_track");


  return (
    <FreelancerShell title="Project" description="Everything the client sees, plus what only you should.">
      <AsyncState query={project} skeleton={<GridSkeleton count={3} />}>
        {(data) => (
          <div className="space-y-8">
            <Panel className="space-y-3">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-xl font-semibold">{data.name}</h2>
                <StatusPill status={data.state} />
                <Badge variant="outline">{data.health.replace("_", " ")}</Badge>
                <Badge variant="secondary">{data.engagementType}</Badge>
              </div>
              <p className="text-sm text-muted-foreground">{data.client}</p>
              <MetricBar label="Progress" value={data.progress} />
            </Panel>

            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <StatCard label="Budget" value={<MoneyAmount amount={data.budget} currency="USD" maximumFractionDigits={0} />} />
              <StatCard label="Paid" value={<MoneyAmount amount={data.paid} currency="USD" maximumFractionDigits={0} />} />
              <StatCard label="Started" value={data.startedAt} />
              <StatCard label="Due" value={data.dueAt} />
            </div>

            <Section title="Milestones">
              <Panel>
                <ul className="divide-y divide-border">
                  {data.milestones.map((milestone) => {
                    const submitted = execution.updates.some(
                      (update) => update.body === `${milestone.name} submitted for client review.`,
                    );
                    return (
                      <li key={milestone.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                        <div>
                          <p className="text-sm font-medium">{milestone.name}</p>
                          <p className="text-xs text-muted-foreground">Due {milestone.due}</p>
                        </div>
                        <div className="flex items-center gap-3">
                          <span className="text-sm font-medium"><MoneyAmount amount={milestone.amount} currency={"USD"} maximumFractionDigits={0} /></span>
                          <StatusPill status={submitted ? "in_review" : milestone.status} />
                          {submitted ? (
                            <span className="text-xs text-muted-foreground">
                              Sent to {data.client} — waiting on acceptance.
                            </span>
                          ) : (
                            <ConfirmAction
                              trigger={
                                <Button size="sm" variant="outline">
                                  Submit for review
                                </Button>
                              }
                              title="Submit this milestone"
                              description="The client is notified and the review clock starts. Payment is released only after acceptance."
                              details={[
                                { label: "Milestone", value: milestone.name },
                                { label: "Amount", value: <MoneyAmount amount={milestone.amount} currency="USD" maximumFractionDigits={0} /> },
                                { label: "Client", value: data.client },
                              ]}
                              acknowledgement="I confirm the work for this milestone is complete and ready for client review."
                              confirmLabel="Submit milestone"
                              onConfirm={() =>
                                postUpdate(
                                  id,
                                  `${milestone.name} submitted for client review.`,
                                  "completed",
                                )
                              }
                            />
                          )}
                        </div>
                      </li>
                    );
                  })}
                </ul>
              </Panel>
            </Section>

            <div className="grid gap-6 lg:grid-cols-3">
              <Section title="Deliverables">
                <Panel>
                  <ul className="space-y-2 text-sm">
                    {data.deliverables.map((item) => (
                      <li key={item.name} className="flex items-center justify-between gap-2">
                        <span>{item.name}</span>
                        <StatusPill status={item.status} />
                      </li>
                    ))}
                  </ul>
                </Panel>
              </Section>
              <Section title="Risks">
                <Panel>
                  <Bullets items={data.risks} />
                </Panel>
              </Section>
              <Section title="Outcome targets">
                <Panel className="space-y-3">
                  {data.outcomeTargets.map((target) => (
                    <KeyValue
                      key={target.metric}
                      items={[
                        { label: target.metric, value: `Target ${target.target}` },
                        { label: "Now", value: target.current },
                      ]}
                    />
                  ))}
                </Panel>
              </Section>
            </div>

            <Section
              title="Status updates"
              description="Post progress to the client. Submissions and acceptances are logged here too."
            >
              <Panel className="space-y-4">
                <Textarea
                  value={draft}
                  onChange={(event) => setDraft(event.target.value)}
                  placeholder="What moved this week, what is next, and anything you need from the client."
                  aria-label="Status update"
                  rows={3}
                />
                <div className="flex flex-wrap items-center gap-2">
                  {UPDATE_STATES.map((state) => (
                    <Button
                      key={state}
                      type="button"
                      size="sm"
                      variant={updateState === state ? "default" : "outline"}
                      onClick={() => setUpdateState(state)}
                    >
                      {state.replace("_", " ")}
                    </Button>
                  ))}
                  <Button
                    type="button"
                    size="sm"
                    className="ms-auto"
                    disabled={draft.trim().length < 3}
                    onClick={() => {
                      postUpdate(id, draft.trim(), updateState);
                      setDraft("");
                    }}
                  >
                    Post update
                  </Button>
                </div>
                {execution.updates.length === 0 ? (
                  <p className="text-sm text-muted-foreground">
                    No updates posted yet. Clients see this feed on their side of the project.
                  </p>
                ) : (
                  <ol className="space-y-3 border-t border-border pt-4">
                    {execution.updates.map((update) => (
                      <li key={update.id} className="space-y-1">
                        <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                          <span className="font-medium text-foreground">{update.author}</span>
                          <Badge variant="outline">{update.state.replace("_", " ")}</Badge>
                          <span>{new Date(update.at).toLocaleString()}</span>
                        </div>
                        <p className="text-sm">{update.body}</p>
                      </li>
                    ))}
                  </ol>
                )}
              </Panel>
            </Section>

            <Section title="Activity">
              <Panel>
                <ol className="space-y-3">
                  {data.activity.map((entry) => (
                    <li key={`${entry.at}-${entry.text}`} className="flex gap-3 text-sm">
                      <span className="w-24 shrink-0 text-xs text-muted-foreground">{entry.at}</span>
                      <span>{entry.text}</span>
                    </li>
                  ))}
                </ol>
              </Panel>
            </Section>

            <section aria-labelledby="delivery-heading" className="space-y-3">
              <h2 id="delivery-heading" className="text-lg font-semibold">
                {wsFor(locale).tabDelivery}
              </h2>
              <WorkspacePanel projectId={id} />
            </section>
          </div>
        )}
      </AsyncState>
    </FreelancerShell>
  );
}
