/**
 * Shared project workspace for both parties (Spec 08): overview, milestones, tasks, files,
 * messages, meetings, activity, money, time, risks and continuity. The same component serves
 * /client/projects/$id and /freelancer/projects/$id; `role` comes from the server.
 */
import { AsyncState, CardSkeleton, EmptyState } from "@/components/states/state-views";
import { Progress } from "@/components/ui/progress";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Panel } from "@/design-system/primitives";
import { ContractPanel } from "@/features/contracts/contract-panel";
import { useWorkspace } from "@/hooks/use-engagement";
import { useI18n } from "@/i18n/provider";
import { wsFor } from "@/i18n/workspace";

import { ContinuityTab } from "./continuity-tab";
import { ActivityTab, MoneyTab, RisksTab } from "./insight-tabs";
import { MilestonesTab } from "./milestones-tab";
import { TaskBoard } from "./task-board";
import { TimeTab } from "./time-tab";

export function WorkspacePanel({ projectId }: { projectId: string }) {
  const { tr, locale } = useI18n();
  const w = wsFor(locale);
  const query = useWorkspace(projectId);
  return (
    <AsyncState query={query} skeleton={<CardSkeleton rows={4} />}>
      {(ws) => {
        const hourly = ws.contractRef?.billingMode === "hourly";
        const milestones = ws.milestones.map((m) => ({ id: m.id, name: m.name }));
        return (
          <div className="space-y-4">
            <Panel className="space-y-2">
              <h3 className="text-base font-semibold">{ws.name}</h3>
              <Progress value={ws.progress} aria-label={w.progress} />
            </Panel>
            <Tabs defaultValue="overview" className="space-y-4">
              <TabsList className="flex h-auto flex-wrap justify-start">
                <TabsTrigger value="overview">{w.tabOverview}</TabsTrigger>
                <TabsTrigger value="milestones">{w.tabMilestones}</TabsTrigger>
                <TabsTrigger value="tasks">{w.tabTasks}</TabsTrigger>
                <TabsTrigger value="files">{w.tabFiles}</TabsTrigger>
                <TabsTrigger value="meetings">{w.tabMeetings}</TabsTrigger>
                <TabsTrigger value="activity">{w.tabActivity}</TabsTrigger>
                <TabsTrigger value="money">{w.tabMoney}</TabsTrigger>
                {hourly ? <TabsTrigger value="time">{w.tabTime}</TabsTrigger> : null}
                <TabsTrigger value="risks">{w.tabRisks}</TabsTrigger>
                {ws.role === "client" ? <TabsTrigger value="continuity">{w.tabContinuity}</TabsTrigger> : null}
              </TabsList>
              <TabsContent value="overview" className="space-y-3">
                {ws.summary ? <p className="text-sm text-muted-foreground">{ws.summary}</p> : null}
                {ws.contractRef ? <ContractPanel contractId={ws.contractRef.id} /> : null}
              </TabsContent>
              <TabsContent value="milestones">
                <MilestonesTab ws={ws} projectId={projectId} />
              </TabsContent>
              <TabsContent value="tasks">
                <TaskBoard projectId={projectId} milestones={milestones} />
              </TabsContent>
              <TabsContent value="files">
                {ws.files.length ? (
                  <ul className="list-disc ps-5 text-sm">
                    {ws.files.map((f, i) => (
                      <li key={`${f.name}-${i}`}>{f.name}</li>
                    ))}
                  </ul>
                ) : (
                  <EmptyState title={w.tabFiles} body={w.empty} />
                )}
              </TabsContent>
              <TabsContent value="meetings">
                {ws.meetings.length ? (
                  <ul className="list-disc ps-5 text-sm">
                    {ws.meetings.map((m, i) => (
                      <li key={`${m.title}-${i}`}>
                        {tr(m.title)} {m.at}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <EmptyState title={w.tabMeetings} body={w.empty} />
                )}
              </TabsContent>
              <TabsContent value="activity">
                <ActivityTab projectId={projectId} />
              </TabsContent>
              <TabsContent value="money">
                <MoneyTab ws={ws} />
              </TabsContent>
              {hourly && ws.contractRef ? (
                <TabsContent value="time">
                  <TimeTab contractId={ws.contractRef.id} role={ws.role} />
                </TabsContent>
              ) : null}
              <TabsContent value="risks">
                <RisksTab projectId={projectId} />
              </TabsContent>
              {ws.role === "client" ? (
                <TabsContent value="continuity">
                  <ContinuityTab
                    projectId={projectId}
                    canEnd={ws.contractRef?.status === "active" || Boolean(ws.handoverId)}
                    handoverId={ws.handoverId}
                  />
                </TabsContent>
              ) : null}
            </Tabs>
          </div>
        );
      }}
    </AsyncState>
  );
}
