import { createFileRoute } from "@tanstack/react-router";
import { motion } from "motion/react";
import { Plus } from "lucide-react";

import { fadeUp, stagger } from "@/animations/presets";
import { useMotionVariants } from "@/animations/use-reduced-motion";
import { AISuggestionList, AIThinkingState } from "@/components/ai/ai-components";
import { AnimatedGrid, TalentCard } from "@/components/marketplace/cards";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import {
  ActivityLog,
  MilestoneTimeline,
  OutcomeTracker,
  ProjectHeader,
} from "@/components/work/work-components";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Panel, SectionHeading, StatCard } from "@/design-system/primitives";
import {
  useAISuggestions,
  useActivity,
  useProjects,
  useTalent,
} from "@/hooks/use-platform-data";
import { AppShell } from "@/layouts/app-shell";
import { useTr } from "@/i18n/provider";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/workspace")({
  head: () => ({
    meta: [
      { title: headText("Workspace — USAM outcome platform") },
      {
        name: "description",
        content:
          headText("Track scoped work, milestones, AI monitoring and verified outcomes across every engagement in one workspace."),
      },
      { property: "og:title", content: headText("Workspace — USAM outcome platform") },
      {
        property: "og:description",
        content: headText("Milestones, AI monitoring and verified outcomes in one workspace."),
      },
    ],
  }),
  component: WorkspacePage,
});

function WorkspacePage() {
  const tr = useTr();
  const projects = useProjects();
  const talent = useTalent();
  const activity = useActivity();
  const suggestions = useAISuggestions();
  const container = useMotionVariants(stagger(0.06));
  const item = useMotionVariants(fadeUp);

  return (
    <AppShell
      title={tr("Delivery workspace")}
      description={tr("Every engagement, from AI discovery to verified outcome.")}
      actions={
        <Button size="sm">
          <Plus className="size-4" aria-hidden />
          {tr("New problem")}
        </Button>
      }
    >
      <motion.div
        initial="hidden"
        animate="visible"
        variants={container}
        className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4"
      >
        {[
          // Only numbers we can count from loaded data. No made-up trends.
          {
            label: tr("Active engagements"),
            value: projects.data ? String(projects.data.results.length) : "—",
            delta: "",
          },
        ].map((stat) => (
          <motion.div key={stat.label} variants={item}>
            <StatCard label={tr(stat.label)} value={stat.value} delta={stat.delta} />
          </motion.div>
        ))}
      </motion.div>

      <Tabs defaultValue="delivery">
        <TabsList>
          <TabsTrigger value="delivery">{tr("Delivery")}</TabsTrigger>
          <TabsTrigger value="ai">{tr("AI monitoring")}</TabsTrigger>
          <TabsTrigger value="talent">{tr("Talent")}</TabsTrigger>
        </TabsList>

        <TabsContent value="delivery" className="space-y-6 pt-4">
          <AsyncState
            query={projects}
            skeleton={<GridSkeleton count={2} />}
            isEmpty={(data) => data.results.length === 0}
          >
            {(data) => {
              const project = data.results[0]!;
              return (
                <div className="space-y-6">
                  <ProjectHeader project={project} />
                  <div className="grid gap-6 lg:grid-cols-[2fr_1fr]">
                    <div className="space-y-4">
                      <SectionHeading title={tr("Milestones")} />
                      <MilestoneTimeline milestones={project.milestones} />
                    </div>
                    <div className="space-y-4">
                      <OutcomeTracker project={project} />
                      <Panel className="space-y-4">
                        <SectionHeading title={tr("Activity")} />
                        <AsyncState
                          query={activity}
                          isEmpty={(d) => d.results.length === 0}
                        >
                          {(d) => <ActivityLog items={d.results.slice(0, 6)} />}
                        </AsyncState>
                      </Panel>
                    </div>
                  </div>
                </div>
              );
            }}
          </AsyncState>
        </TabsContent>

        <TabsContent value="ai" className="space-y-4 pt-4">
          <AsyncState
            query={suggestions}
            skeleton={<AIThinkingState />}
            isEmpty={(data) => data.results.length === 0}
          >
            {(data) => <AISuggestionList suggestions={data.results} />}
          </AsyncState>
        </TabsContent>

        <TabsContent value="talent" className="pt-4">
          <AsyncState
            query={talent}
            skeleton={<GridSkeleton count={3} />}
            isEmpty={(data) => data.results.length === 0}
          >
            {(data) => (
              <AnimatedGrid columns={3}>
                {data.results.slice(0, 3).map((provider) => (
                  <TalentCard key={provider.id} provider={provider} />
                ))}
              </AnimatedGrid>
            )}
          </AsyncState>
        </TabsContent>
      </Tabs>
    </AppShell>
  );
}
