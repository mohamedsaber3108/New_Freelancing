/** Shared project workspace: overview through outcome, for every engagement type. */
import { useState } from "react";

import { AsyncState, CardSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { Textarea } from "@/components/ui/textarea";
import { ScrollArea, ScrollBar } from "@/components/ui/scroll-area";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Panel, Text } from "@/design-system/primitives";
import {
  AIPanel,
  BlockView,
  Bullets,
  ConfirmAction,
  DataTable,
  HealthBadge,
  KeyValue,
  MetricGrid,
  OrgShell,
  RiskBadge,
  Section,
  StatusPill,
} from "@/features/org/kit";
import { ProjectMemory } from "@/features/org/project-memory";
import { WorkspacePanel } from "@/features/workspace/workspace-panel";
import { wsFor } from "@/i18n/workspace";
import { useFundMilestone, useRequestChanges } from "@/hooks/use-platform-data";
import { useProjectWorkspace } from "@/hooks/use-org";
import { hasHostedCheckout, openHostedCheckout } from "@/features/engagement/hosted-checkout";
import { autoReleaseDaysLeft } from "@/features/engagement/payment-state";
import { useI18n } from "@/i18n/provider";
import { EMPTY_EXECUTION, useProjectExecutionStore, type StatusUpdate } from "@/stores/project-execution-store";
import type { OrgPersona } from "@/types/org";

const TABS = [
  "overview",
  "timeline",
  "tasks",
  "milestones",
  "deliverables",
  "files",
  "data-room",
  "messages",
  "meetings",
  "approvals",
  "changes",
  "qa",
  "risks",
  "dependencies",
  "activity",
  "updates",
  "memory",
  "ai-pm",
  "contract",
  "finance",
  "outcome",
] as const;

const LABELS: Record<(typeof TABS)[number], string> = {
  overview: "Overview",
  timeline: "Timeline",
  tasks: "Tasks",
  milestones: "Milestones",
  deliverables: "Deliverables",
  files: "Files",
  "data-room": "Data room",
  messages: "Messages",
  meetings: "Meetings",
  approvals: "Approvals",
  changes: "Change requests",
  qa: "QA",
  risks: "Risks",
  dependencies: "Dependencies",
  activity: "Activity",
  updates: "Status updates",
  memory: "Project memory",
  "ai-pm": "AI project manager",
  contract: "Contract",
  finance: "Finance",
  outcome: "Outcome",
};

export function ProjectWorkspaceView({ persona, id }: { persona: OrgPersona; id: string }) {
  const project = useProjectWorkspace(id);
  const { tr, locale } = useI18n();
  const fundMilestone = useFundMilestone();
  const requestChanges = useRequestChanges();
  const [receipt, setReceipt] = useState<string | null>(null);
  const [updateDraft, setUpdateDraft] = useState("");
  const [updateState, setUpdateState] = useState<StatusUpdate["state"]>("on_track");

  const execution = useProjectExecutionStore((state) => state.byProject[id]) ?? EMPTY_EXECUTION;
  const decideDeliverable = useProjectExecutionStore((state) => state.decideDeliverable);
  const acceptMilestone = useProjectExecutionStore((state) => state.acceptMilestone);
  const payInvoice = useProjectExecutionStore((state) => state.payInvoice);
  const postUpdate = useProjectExecutionStore((state) => state.postUpdate);

  const deliverableStatus = (deliverableId: string, fallback: string) => {
    const decision = execution.deliverables[deliverableId]?.decision;
    if (decision === "accepted") return "accepted";
    if (decision === "revision_requested") return "revision_requested";
    return fallback;
  };

  return (
    <OrgShell persona={persona} title={tr("Project workspace")} description={tr("Shared with your provider — one source of truth.")}>
      <AsyncState query={project} skeleton={<CardSkeleton rows={6} />}>
        {(data) => (
          <div className="space-y-6">
            <Panel className="space-y-3">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h2 className="text-xl font-semibold tracking-[-0.01em]">{data.name}</h2>
                  <p className="text-sm text-muted-foreground">
                    {data.engagementType} · {data.provider}{" · "}{tr("for")}{" "}{data.client}
                  </p>
                </div>
                <HealthBadge health={data.health} />
              </div>
              <Progress value={data.progress} />
              <p className="text-sm text-muted-foreground">{data.healthExplanation}</p>
            </Panel>

            {receipt ? (
              <Panel variant="muted" className="text-sm">
                {receipt}
              </Panel>
            ) : null}

            <Tabs defaultValue="overview">
              <ScrollArea className="w-full">
                <TabsList className="w-max">
                  <TabsTrigger value="delivery">{wsFor(locale).tabDelivery}</TabsTrigger>
                  {TABS.map((tab) => (
                    <TabsTrigger key={tab} value={tab}>
                      {tr(LABELS[tab])}
                    </TabsTrigger>
                  ))}
                </TabsList>
                <ScrollBar orientation="horizontal" />
              </ScrollArea>

              <TabsContent value="delivery" className="pt-4">
                <WorkspacePanel projectId={id} />
              </TabsContent>

              <TabsContent value="overview" className="space-y-6 pt-4">
                <MetricGrid items={data.metrics} />
                <Section title={tr("Summary")}>
                  <Panel className="space-y-3">
                    <p className="text-sm text-muted-foreground">{data.summary}</p>
                    <KeyValue
                      items={[
                        { label: "Started", value: data.startedAt },
                        { label: "Due", value: data.dueAt },
                        { label: "Engagement", value: data.engagementType },
                        { label: "Contract", value: data.contract.id },
                      ]}
                    />
                  </Panel>
                </Section>
                <AIPanel title={tr("Health explanation")}>
                  <p className="text-sm">{data.healthExplanation}</p>
                </AIPanel>
              </TabsContent>

              <TabsContent value="timeline" className="pt-4">
                <BlockView block={{ kind: "timeline", title: tr("Delivery timeline"), items: data.timeline }} />
              </TabsContent>

              <TabsContent value="tasks" className="pt-4">
                <BlockView
                  block={{
                    kind: "kanban",
                    title: "Tasks",
                    columns: data.tasks.map((column) => ({ name: column.name, cards: column.cards })),
                  }}
                />
                <div className="pt-6">
                  <DataTable
                    columns={["Task", "Assignee", "Priority", "Due", "Depends on"]}
                    rows={data.tasks.flatMap((column) =>
                      column.cards.map((card) => ({
                        id: card.id,
                        cells: [card.title, card.assignee, card.priority, card.due, card.dependsOn ?? "—"],
                        status: column.name.toLowerCase().replace(/\s/g, "_"),
                      })),
                    )}
                  />
                </div>
              </TabsContent>

              <TabsContent value="milestones" className="space-y-4 pt-4">
                {data.milestones.map((milestone) => {
                  const accepted = execution.milestones[milestone.id]?.accepted ?? milestone.acceptance === "accepted";
                  const pendingDeliverables = data.deliverables.filter(
                    (deliverable) =>
                      deliverable.milestone === milestone.name &&
                      deliverableStatus(deliverable.id, deliverable.status) !== "accepted",
                  );
                  const invoice = execution.invoices.find((item) => item.milestoneId === milestone.id);
                  return (
                  <Panel key={milestone.id} className="space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <p className="font-medium">{milestone.name}</p>
                        <p className="text-sm text-muted-foreground">
                          {tr("Due")}{" "}{milestone.due} · {milestone.amount}
                        </p>
                      </div>
                      <div className="flex gap-2">
                        <StatusPill status={invoice?.status === "paid" ? "released" : milestone.payment} />
                        <StatusPill status={accepted ? "accepted" : milestone.acceptance} />
                      </div>
                    </div>
                    <Progress value={milestone.progress} />
                    <p className="text-xs text-muted-foreground">{tr("Deliverables")}{": "}{milestone.deliverables.join(", ")}</p>
                    {milestone.payment === "unfunded" ? (
                      <ConfirmAction
                        trigger={<Button size="sm">{tr("Fund this milestone")}</Button>}
                        title={`${tr("Fund")} ${milestone.name}`}
                        description={tr("Funds move into escrow now and are released only when you accept the milestone.")}
                        details={[
                          { label: "Amount", value: milestone.amount },
                          { label: tr("Release condition"), value: "Your acceptance" },
                          { label: "Refundable", value: "Yes, until work starts" },
                        ]}
                        acknowledgement={`${tr("I authorise moving")} ${milestone.amount} ${tr("into escrow.")}`}
                        confirmLabel={`${tr("Fund")} ${milestone.amount}`}
                        pending={fundMilestone.isPending}
                        onConfirm={() =>
                          fundMilestone.mutate(
                            { milestoneId: milestone.id },
                            {
                              onError: () => setReceipt(tr("The payment could not start. Nothing was charged.")),
                              onSuccess: (result) => {
                                // A provider takes the buyer to its hosted page. Funds count only
                                // after the provider confirms, so no receipt is shown here.
                                if (result.checkout && hasHostedCheckout(result.checkout))
                                  openHostedCheckout(result.checkout).catch(() =>
                                    setReceipt(tr("The payment could not start. Nothing was charged.")),
                                  );
                                else if (result.status === "funded") setReceipt(tr("Milestone funded into escrow."));
                                else setReceipt(tr("Your payment is being confirmed."));
                              },
                            },
                          )
                        }
                      />
                    ) : accepted ? (
                      <p className="text-xs text-muted-foreground">
                        {tr("Accepted")}{invoice ? ` · ${tr("invoice")} ${invoice.id} ${invoice.status === "paid" ? "paid" : "issued"}` : ""}{". "}{tr("See Finance for the payment record.")}
                      </p>
                    ) : pendingDeliverables.length > 0 ? (
                      <Panel variant="muted" className="text-xs text-muted-foreground">
                        {tr("Waiting on")}{" "}{pendingDeliverables.length}{" "}{tr("deliverable")}
                        {pendingDeliverables.length === 1 ? "" : "s"}{" "}{tr("to be accepted first")}{":"}{" "}
                        {pendingDeliverables.map((deliverable) => deliverable.name).join(", ")}.
                      </Panel>
                    ) : (
                      <>
                      {milestone.autoReleaseAt ? (
                        <AutoReleaseNotice at={milestone.autoReleaseAt} />
                      ) : null}
                      {milestone.acceptance === "in_review" ? (
                        <Button
                          size="sm"
                          variant="outline"
                          disabled={requestChanges.isPending}
                          onClick={() => requestChanges.mutate({ milestoneId: milestone.id })}
                        >
                          {tr("Request changes")}
                        </Button>
                      ) : null}
                      <ConfirmAction
                        trigger={<Button size="sm">{tr("Accept milestone and release payment")}</Button>}
                        title={`${tr("Accept")} ${milestone.name}`}
                        description={tr("Acceptance issues the invoice and releases the escrowed payment to the provider. The revision window closes.")}
                        details={[
                          { label: "Release", value: milestone.amount },
                          { label: tr("Revisions after acceptance"), value: "None" },
                        ]}
                        acknowledgement={`${tr("I accept this milestone and authorise releasing")} ${milestone.amount}.`}
                        confirmLabel={tr("Accept and release")}
                        onConfirm={() => {
                          const issued = acceptMilestone(id, {
                            id: milestone.id,
                            name: milestone.name,
                            amount: milestone.amount,
                          });
                          setReceipt(
                            `${milestone.name} accepted. Invoice ${issued.id} for ${milestone.amount} issued — clear it in Finance.`,
                          );
                        }}
                      />
                      </>
                    )}
                  </Panel>
                  );
                })}
              </TabsContent>

              <TabsContent value="deliverables" className="space-y-4 pt-4">
                <Panel variant="muted" className="text-sm text-muted-foreground">
                  {tr("A milestone can only be accepted — and its payment released — once every deliverable under it has been accepted here.")}
                </Panel>
                {data.deliverables.map((deliverable) => (
                  <Panel key={deliverable.id} className="space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <p className="font-medium">{deliverable.name}</p>
                        <p className="text-sm text-muted-foreground">
                          {deliverable.milestone}{" · "}{tr("submitted")}{" "}{deliverable.submittedAt}
                        </p>
                      </div>
                      <StatusPill status={deliverableStatus(deliverable.id, deliverable.status)} />
                    </div>
                    <p className="text-sm text-muted-foreground">{deliverable.note}</p>
                    {deliverableStatus(deliverable.id, deliverable.status) === "submitted" ||
                    deliverableStatus(deliverable.id, deliverable.status) === "in_review" ? (
                      <div className="flex flex-wrap gap-2">
                        <ConfirmAction
                          trigger={<Button size="sm">{tr("Accept deliverable")}</Button>}
                          title={`${tr("Accept")} ${deliverable.name}`}
                          description={tr("Acceptance is final and counts towards milestone completion.")}
                          acknowledgement={tr("I have reviewed this deliverable and accept it.")}
                          confirmLabel={tr("Accept")}
                          onConfirm={() => {
                            decideDeliverable(id, deliverable.id, "accepted");
                            setReceipt(`${deliverable.name} accepted.`);
                          }}
                        />
                        <ConfirmAction
                          trigger={
                            <Button size="sm" variant="outline">
                              {tr("Request revision")}
                            </Button>
                          }
                          title={`${tr("Request a revision of")} ${deliverable.name}`}
                          description={tr("The provider is notified and the acceptance window restarts when they resubmit.")}
                          acknowledgement={tr("I understand this uses one of the included revision rounds.")}
                          confirmLabel={tr("Request revision")}
                          onConfirm={() => setReceipt(`Revision requested for ${deliverable.name}.`)}
                        />
                        <ConfirmAction
                          trigger={
                            <Button size="sm" variant="outline">
                              {tr("Request revision")}
                            </Button>
                          }
                          title={`${tr("Request a revision on")} ${deliverable.name}`}
                          description={tr("The provider reworks this deliverable. Its milestone stays unpaid until you accept.")}
                          acknowledgement={tr("I am sending this deliverable back for revision.")}
                          confirmLabel={tr("Request revision")}
                          onConfirm={() => {
                            decideDeliverable(id, deliverable.id, "revision_requested");
                            setReceipt(`${deliverable.name} sent back for revision.`);
                          }}
                        />
                      </div>
                    ) : null}
                  </Panel>
                ))}
              </TabsContent>

              <TabsContent value="files" className="pt-4">
                <DataTable
                  columns={["File", "Size", "Owner", "Added"]}
                  rows={data.files
                    .filter((file) => file.room === "shared")
                    .map((file) => ({ id: file.id, cells: [file.name, file.size, file.owner, file.at], status: "shared" }))}
                />
              </TabsContent>

              <TabsContent value="data-room" className="space-y-4 pt-4">
                <Panel variant="muted" className="text-sm text-muted-foreground">
                  {tr("Data room files are restricted. Access is logged and can be revoked at any time.")}
                </Panel>
                <DataTable
                  columns={["File", "Size", "Owner", "Added"]}
                  rows={data.files
                    .filter((file) => file.room === "data_room")
                    .map((file) => ({ id: file.id, cells: [file.name, file.size, file.owner, file.at], status: "restricted" }))}
                />
              </TabsContent>

              <TabsContent value="messages" className="space-y-3 pt-4">
                {data.messages.map((message) => (
                  <Panel key={message.id} className="space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <p className="text-sm font-medium">{message.author}</p>
                      <span className="text-xs text-muted-foreground">{message.at}</span>
                    </div>
                    <p className="text-sm text-muted-foreground">{tr(message.body)}</p>
                  </Panel>
                ))}
              </TabsContent>

              <TabsContent value="meetings" className="pt-4">
                <DataTable
                  columns={["Meeting", "When", "Attendees"]}
                  rows={data.meetings.map((meeting) => ({
                    id: meeting.id,
                    cells: [meeting.title, meeting.at, meeting.attendees.join(", ")],
                    status: "scheduled",
                  }))}
                />
              </TabsContent>

              <TabsContent value="approvals" className="space-y-3 pt-4">
                {data.approvals.map((approval) => (
                  <Panel key={approval.id} className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <p className="font-medium">{tr(approval.title)}</p>
                      <p className="text-sm text-muted-foreground">
                        {tr("Requested by")}{" "}{approval.requestedBy}{" · "}{tr("due")}{" "}{approval.due}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <StatusPill status={approval.status} />
                      {approval.status === "pending" ? (
                        <ConfirmAction
                          trigger={<Button size="sm">{tr("Decide")}</Button>}
                          title={`${tr("Approve")} ${approval.title}`}
                          description={tr("Approval is recorded against your name and may commit budget or timeline.")}
                          acknowledgement={tr("I approve this item on behalf of my organisation.")}
                          confirmLabel={tr("Approve")}
                          onConfirm={() => setReceipt(`${approval.title} approved.`)}
                        />
                      ) : null}
                    </div>
                  </Panel>
                ))}
              </TabsContent>

              <TabsContent value="changes" className="space-y-4 pt-4">
                {data.changeRequests.map((change) => (
                  <Panel key={change.id} className="space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <p className="font-medium">
                          {change.id} — {tr(change.title)}
                        </p>
                        <p className="text-sm text-muted-foreground">{tr("Raised by")}{" "}{change.raisedBy}</p>
                      </div>
                      <StatusPill status={change.status} />
                    </div>
                    <KeyValue
                      items={[
                        { label: tr("Original scope"), value: change.originalScope },
                        { label: tr("Requested change"), value: change.requestedChange },
                        { label: tr("Timeline impact"), value: change.timelineImpact },
                        { label: tr("Budget impact"), value: change.budgetImpact },
                        { label: "Dependencies", value: change.dependencies.join(", ") },
                      ]}
                    />
                    {change.status === "pending" ? (
                      <div className="flex flex-wrap gap-2">
                        <ConfirmAction
                          trigger={<Button size="sm">{tr("Approve change")}</Button>}
                          title={`${tr("Approve")} ${change.id}`}
                          description={tr("Approving changes the contract scope, the timeline and the amount you will pay.")}
                          details={[
                            { label: tr("Timeline impact"), value: change.timelineImpact },
                            { label: tr("Budget impact"), value: change.budgetImpact },
                          ]}
                          acknowledgement={`${tr("I approve the additional")} ${change.budgetImpact} ${tr("and")} ${change.timelineImpact}.`}
                          confirmLabel={tr("Approve change request")}
                          onConfirm={() => setReceipt(`${change.id} approved. Scope and contract updated.`)}
                        />
                        <ConfirmAction
                          trigger={
                            <Button size="sm" variant="outline">
                              {tr("Reject change")}
                            </Button>
                          }
                          title={`${tr("Reject")} ${change.id}`}
                          description={tr("The provider continues with the original scope.")}
                          acknowledgement={tr("I understand the original scope and timeline stay in force.")}
                          confirmLabel={tr("Reject change request")}
                          onConfirm={() => setReceipt(`${change.id} rejected. Original scope stands.`)}
                        />
                      </div>
                    ) : null}
                  </Panel>
                ))}
              </TabsContent>

              <TabsContent value="qa" className="pt-4">
                <DataTable
                  columns={["Check", "Detail"]}
                  rows={data.qa.map((check) => ({ id: check.id, cells: [check.check, check.detail], status: check.status }))}
                />
              </TabsContent>

              <TabsContent value="risks" className="space-y-4 pt-4">
                {data.risks.map((risk) => (
                  <Panel key={risk.id} className="space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="font-medium">{tr(risk.title)}</p>
                      <div className="flex items-center gap-2">
                        <RiskBadge risk={risk.severity} />
                        <Badge variant="secondary">{Math.round(risk.probability * 100)}{"% "}{tr("likely")}</Badge>
                      </div>
                    </div>
                    <KeyValue
                      items={[
                        { label: "Impact", value: risk.impact },
                        { label: "Owner", value: risk.owner },
                        { label: "Mitigation", value: risk.mitigation },
                      ]}
                    />
                    <AIPanel title={tr("AI recommendation")}>
                      <p className="text-sm">{risk.aiRecommendation}</p>
                    </AIPanel>
                  </Panel>
                ))}
              </TabsContent>

              <TabsContent value="dependencies" className="pt-4">
                <DataTable
                  columns={["Dependency", "Owner", "Blocks"]}
                  rows={data.dependencies.map((dep) => ({
                    id: dep.id,
                    cells: [dep.title, dep.owner, dep.blocks],
                    status: dep.status,
                  }))}
                />
              </TabsContent>

              <TabsContent value="activity" className="pt-4">
                <BlockView block={{ kind: "timeline", title: "Activity", items: data.activity }} />
              </TabsContent>

              <TabsContent value="updates" className="space-y-4 pt-4">
                <Panel className="space-y-3">
                  <h3 className="text-sm font-medium">{tr("Post a status update")}</h3>
                  <Textarea
                    value={updateDraft}
                    onChange={(event) => setUpdateDraft(event.target.value)}
                    placeholder={tr("What moved, what is next, anything the other side should know.")}
                    aria-label={tr("New status update")}
                  />
                  <div className="flex flex-wrap items-center gap-2">
                    {(["on_track", "at_risk", "blocked", "completed"] as const).map((state) => (
                      <Button
                        key={state}
                        type="button"
                        size="sm"
                        variant={updateState === state ? "default" : "outline"}
                        aria-pressed={updateState === state}
                        onClick={() => setUpdateState(state)}
                      >
                        {tr(state.replace(/_/g, " "))}
                      </Button>
                    ))}
                    <Button
                      size="sm"
                      disabled={updateDraft.trim().length === 0}
                      onClick={() => {
                        postUpdate(id, updateDraft.trim(), updateState);
                        setUpdateDraft("");
                        setReceipt("Status update posted to the project.");
                      }}
                    >
                      {tr("Post update")}
                    </Button>
                  </div>
                </Panel>

                {execution.updates.length === 0 ? (
                  <Panel variant="muted" className="text-sm text-muted-foreground">
                    {tr("No status updates yet. Accepting a milestone or clearing a payment also records one here.")}
                  </Panel>
                ) : (
                  execution.updates.map((update) => (
                    <Panel key={update.id} className="space-y-1">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <StatusPill status={update.state} />
                          <p className="text-sm font-medium">{update.author}</p>
                        </div>
                        <span className="text-xs text-muted-foreground">
                          {new Date(update.at).toLocaleString()}
                        </span>
                      </div>
                      <p className="text-sm text-muted-foreground">{tr(update.body)}</p>
                    </Panel>
                  ))
                )}
              </TabsContent>

              <TabsContent value="memory" className="pt-4">
                <ProjectMemory data={data} />
              </TabsContent>

              <TabsContent value="ai-pm" className="space-y-6 pt-4">
                <AIPanel title={tr("Project summary")}>
                  <p className="text-sm">{data.aiPm.summary}</p>
                </AIPanel>
                <div className="grid gap-4 md:grid-cols-2">
                  <Panel className="space-y-2">
                    <Text token="label">{tr("What changed")}</Text>
                    <Bullets items={data.aiPm.changed} />
                  </Panel>
                  <Panel className="space-y-2">
                    <Text token="label">{tr("What is late")}</Text>
                    <Bullets items={data.aiPm.late} />
                  </Panel>
                  <Panel className="space-y-2">
                    <Text token="label">{tr("What is blocked")}</Text>
                    <Bullets items={data.aiPm.blocked} />
                  </Panel>
                  <Panel className="space-y-2">
                    <Text token="label">{tr("Recommended actions")}</Text>
                    <Bullets items={data.aiPm.recommendedActions} />
                  </Panel>
                </div>
                <Panel>
                  <KeyValue
                    items={[
                      { label: tr("Risk prediction"), value: data.aiPm.riskPrediction },
                      { label: tr("Resource issue"), value: data.aiPm.resourceIssue },
                      { label: tr("Deadline prediction"), value: data.aiPm.deadlinePrediction },
                    ]}
                  />
                </Panel>
              </TabsContent>

              <TabsContent value="contract" className="space-y-4 pt-4">
                <Panel className="space-y-3">
                  <KeyValue
                    items={[
                      { label: "Contract", value: data.contract.id },
                      { label: "Type", value: data.contract.type },
                      { label: "Signed", value: data.contract.signedAt },
                      { label: "Value", value: data.contract.value },
                    ]}
                  />
                  <Bullets items={data.contract.terms} />
                </Panel>
                <ConfirmAction
                  trigger={<Button variant="outline">{tr("Request contract change")}</Button>}
                  title={tr("Request a contract change")}
                  description={tr("A contract change is drafted for both parties to sign. Nothing changes until both sign.")}
                  acknowledgement={tr("I understand this starts a formal contract amendment.")}
                  confirmLabel={tr("Request amendment")}
                  onConfirm={() => setReceipt("Contract amendment requested. Both parties must sign.")}
                />
              </TabsContent>

              <TabsContent value="finance" className="space-y-6 pt-4">
                <Section title={tr("Milestones")}>
                  <DataTable
                    columns={["Milestone", "Amount"]}
                    rows={data.finance.milestones.map((item, index) => ({
                      id: `fm-${index}`,
                      cells: [item.label, item.amount],
                      status: item.status,
                    }))}
                  />
                </Section>
                <Section title={tr("Invoices")}>
                  <DataTable
                    columns={["Invoice", "Amount", "Due"]}
                    rows={[
                      ...execution.invoices.map((invoice) => ({
                        id: invoice.id,
                        cells: [`${invoice.id} — ${invoice.milestoneName}`, invoice.amount, invoice.due],
                        status: invoice.status,
                      })),
                      ...data.finance.invoices.map((invoice) => ({
                        id: invoice.id,
                        cells: [invoice.id, invoice.amount, invoice.due],
                        status: invoice.status,
                      })),
                    ]}
                  />
                  {execution.invoices.filter((invoice) => invoice.status === "issued").length > 0 ? (
                    <div className="space-y-2 pt-3">
                      {execution.invoices
                        .filter((invoice) => invoice.status === "issued")
                        .map((invoice) => (
                          <Panel key={invoice.id} className="flex flex-wrap items-center justify-between gap-3">
                            <div>
                              <p className="text-sm font-medium">
                                {invoice.id} · {invoice.amount}
                              </p>
                              <p className="text-xs text-muted-foreground">
                                {invoice.milestoneName}{" · "}{tr("issued")}{" "}{invoice.issuedAt}{" · "}{tr("due")}{" "}{invoice.due}
                              </p>
                            </div>
                            <ConfirmAction
                              trigger={<Button size="sm">{tr("Release payment")}</Button>}
                              title={`${tr("Clear")} ${invoice.id}`}
                              description={tr("The escrowed amount moves to the provider and the payment is recorded against this project.")}
                              details={[
                                { label: "Amount", value: invoice.amount },
                                { label: "Milestone", value: invoice.milestoneName },
                              ]}
                              acknowledgement={`${tr("I authorise paying")} ${invoice.amount} ${tr("against")} ${invoice.id}.`}
                              confirmLabel={tr("Release payment")}
                              onConfirm={() => {
                                payInvoice(id, invoice.id);
                                setReceipt(`${invoice.amount} released against ${invoice.id}.`);
                              }}
                            />
                          </Panel>
                        ))}
                    </div>
                  ) : null}
                </Section>
                <Section title={tr("Payments")}>
                  <DataTable
                    columns={["Payment", "Amount", "Method", "Date"]}
                    rows={[
                      ...execution.payments.map((payment) => ({
                        id: payment.id,
                        cells: [`${payment.id} — ${payment.invoiceId}`, payment.amount, payment.method, payment.at],
                        status: "settled",
                      })),
                      ...data.finance.payments.map((payment) => ({
                        id: payment.id,
                        cells: [payment.id, payment.amount, payment.method, payment.at],
                        status: "settled",
                      })),
                    ]}
                  />
                </Section>
                <Panel>
                  <KeyValue
                    items={[
                      { label: "Fees", value: data.finance.fees },
                      { label: "Payouts", value: data.finance.payouts },
                      { label: "Refunds", value: data.finance.refunds },
                      { label: "Credits", value: data.finance.credits },
                    ]}
                  />
                </Panel>
              </TabsContent>

              <TabsContent value="outcome" className="space-y-4 pt-4">
                <Panel className="space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="font-medium">{data.outcome.metric}</p>
                    <StatusPill status={data.outcome.acceptance} />
                  </div>
                  <MetricGrid
                    items={[
                      { label: "Baseline", value: data.outcome.baseline },
                      { label: "Target", value: data.outcome.target },
                      { label: "Current", value: data.outcome.current },
                      { label: "Confidence", value: `${Math.round(data.outcome.confidence * 100)}%` },
                    ]}
                  />
                  <KeyValue
                    items={[
                      { label: "Measurement", value: data.outcome.measurement },
                      { label: "Dependencies", value: data.outcome.dependencies.join(", ") },
                    ]}
                  />
                  <div>
                    <Text token="label">{tr("Evidence")}</Text>
                    <Bullets items={data.outcome.evidence} />
                  </div>
                  <ConfirmAction
                    trigger={<Button>{tr("Verify outcome")}</Button>}
                    title={tr("Verify this outcome")}
                    description={tr("Verification is published as proof of work for both parties and cannot be edited afterwards.")}
                    details={[
                      { label: "Metric", value: data.outcome.metric },
                      { label: "Current", value: data.outcome.current },
                      { label: "Target", value: data.outcome.target },
                    ]}
                    acknowledgement={tr("I confirm the evidence supports this outcome and agree to publish it.")}
                    confirmLabel={tr("Verify and publish")}
                    onConfirm={() => setReceipt("Outcome verified and published as proof of work.")}
                  />
                </Panel>
              </TabsContent>
            </Tabs>
          </div>
        )}
      </AsyncState>
    </OrgShell>
  );
}

/** Counts down to the date the platform accepts for the client if nobody answers. */
function AutoReleaseNotice({ at }: { at: string }) {
  const { tr } = useI18n();
  const days = autoReleaseDaysLeft(at, Date.now());
  if (days === null) return null;
  return (
    <p className="text-xs text-muted-foreground" role="status">
      {days > 0
        ? tr("Auto-approves if you do not respond:") + ` ${days} ` + (days === 1 ? tr("day left") : tr("days left"))
        : tr("Auto-approval is due. Accept or request changes now.")}
    </p>
  );
}
