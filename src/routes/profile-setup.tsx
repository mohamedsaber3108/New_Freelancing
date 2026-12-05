import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { ArrowRight, Check, Circle } from "lucide-react";

import { AsyncState, CardSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { Panel, Text } from "@/design-system/primitives";
import { AppShell } from "@/layouts/app-shell";
import { useProfileCompleteness } from "@/hooks/use-auth";
import { useSession } from "@/hooks/use-session";
import { tourForRole } from "@/features/onboarding/guidance-config";
import { roleHome } from "@/navigation/nav-config";
import { useGuidanceStore } from "@/stores/guidance-store";

export const Route = createFileRoute("/profile-setup")({
  head: () => ({
    meta: [
      { title: "Profile setup — USAM" },
      {
        name: "description",
        content:
          "Track your profile completeness and finish the steps that most improve your matches.",
      },
      { property: "og:title", content: "Profile setup — USAM" },
      { property: "og:description", content: "Finish the steps that most improve your matches." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: ProfileSetupPage,
});

function ProfileSetupPage() {
  const query = useProfileCompleteness();
  const navigate = useNavigate();
  const { user } = useSession();
  const startTour = useGuidanceStore((s) => s.startTour);
  const setChecklistOpen = useGuidanceStore((s) => s.setChecklistOpen);

  return (
    <AppShell
      title="Profile setup"
      description="Nothing here is mandatory today. Each step raises how well we can match you."
      actions={
        <div className="flex flex-wrap gap-2">
          <Button
            onClick={() => {
              startTour();
              // Open the tour on its first stop (one history entry, so Back returns here).
              const first = tourForRole(user?.role ?? "guest")[0];
              void navigate({ to: first ? first.to : roleHome[user?.role ?? "guest"] });
            }}
          >
            Take the tour
            <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
          </Button>
          <Button asChild variant="outline">
            <Link to="/workspace">Skip to workspace</Link>
          </Button>
        </div>
      }
    >
      <AsyncState query={query} skeleton={<CardSkeleton rows={5} />}>
        {(data) => {
          const next = data.tasks.find((task) => !task.done);
          return (
            <div className="space-y-6">
              <Panel>
                <div className="flex flex-wrap items-end justify-between gap-4">
                  <div>
                    <Text token="caption">Profile completeness</Text>
                    <p className="mt-1 text-3xl font-semibold tracking-tight">{data.score}%</p>
                  </div>
                  {next ? (
                    <div className="max-w-sm text-end">
                      <Text token="caption">Recommended next</Text>
                      <p className="mt-1 text-sm font-medium">{next.label}</p>
                      <p className="text-sm text-muted-foreground">{next.body}</p>
                    </div>
                  ) : null}
                </div>
                <Progress value={data.score} className="mt-5" aria-label="Profile completeness" />
              </Panel>

              <div className="grid gap-3">
                {data.tasks.map((task) => (
                  <Panel key={task.id} padding="sm" className="flex flex-wrap items-center gap-4">
                    <span
                      className={
                        task.done
                          ? "grid size-8 shrink-0 place-items-center rounded-full bg-primary/10 text-primary"
                          : "grid size-8 shrink-0 place-items-center rounded-full bg-muted text-muted-foreground"
                      }
                      aria-hidden
                    >
                      {task.done ? <Check className="size-4" /> : <Circle className="size-4" />}
                    </span>
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <p className="font-medium">{task.label}</p>
                        {task.optional ? <Badge variant="secondary">Optional</Badge> : null}
                        <span className="text-xs text-muted-foreground">+{task.weight}%</span>
                      </div>
                      <p className="text-sm text-muted-foreground">{task.body}</p>
                    </div>
                    {!task.done ? (
                      <Button variant="outline" size="sm" onClick={() => setChecklistOpen(true)}>
                        Start
                        <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
                      </Button>
                    ) : (
                      <span className="text-sm text-muted-foreground">Done</span>
                    )}
                  </Panel>
                ))}
              </div>
            </div>
          );
        }}
      </AsyncState>
    </AppShell>
  );
}
