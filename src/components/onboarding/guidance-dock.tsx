/**
 * Getting-started dock: the first-login tour (which runs on the real
 * interface, not a slideshow) plus a persistent checklist that can be
 * reopened at any time. Frontend-only, persisted in the guidance store.
 */
import { Link, useNavigate } from "@tanstack/react-router";
import { ArrowRight, Check, ListChecks, PartyPopper, X } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { checklistForRole, tourForRole } from "@/features/onboarding/guidance-config";
import { useSession } from "@/hooks/use-session";
import { cn } from "@/lib/utils";
import { useGuidanceStore } from "@/stores/guidance-store";
import { useTr } from "@/i18n/provider";

export function GuidanceDock() {
  const tr = useTr();
  const { user, isAuthenticated } = useSession();
  const role = user?.role ?? "guest";
  const navigate = useNavigate();

  const tourStatus = useGuidanceStore((s) => s.tourStatus);
  const tourStep = useGuidanceStore((s) => s.tourStep);
  const nextTourStep = useGuidanceStore((s) => s.nextTourStep);
  const prevTourStep = useGuidanceStore((s) => s.prevTourStep);
  const endTour = useGuidanceStore((s) => s.endTour);
  const startTour = useGuidanceStore((s) => s.startTour);
  const completedTasks = useGuidanceStore((s) => s.completedTasks);
  const toggleTask = useGuidanceStore((s) => s.toggleTask);
  const checklistOpen = useGuidanceStore((s) => s.checklistOpen);
  const setChecklistOpen = useGuidanceStore((s) => s.setChecklistOpen);

  const stops = tourForRole(role);
  const tasks = checklistForRole(role);
  const stop = stops[Math.min(tourStep, stops.length - 1)];
  const running = tourStatus === "running" && isAuthenticated;

  // The tour moves to a stop's page only when the user presses Next/Back/Replay.
  // It must not navigate on mount: the dock remounts on every page, so that would
  // pull the user back to the stop after each click and trap the browser Back button.
  const goToStop = (index: number) => {
    const target = stops[Math.min(Math.max(index, 0), stops.length - 1)];
    if (target) void navigate({ to: target.to });
  };

  if (!isAuthenticated) return null;

  const done = tasks.filter((t) => completedTasks.includes(t.id)).length;
  const allDone = done === tasks.length;

  return (
    <div className="pointer-events-none fixed bottom-20 z-40 flex flex-col items-start gap-3 start-4 sm:bottom-6 sm:start-6">
      {running && stop ? (
        <div
          role="dialog"
          aria-label={tr("Product tour")}
          className="pointer-events-auto w-[min(22rem,calc(100vw-2rem))] rounded-xl border border-border bg-background p-4 shadow-xl"
        >
          <div className="flex items-center justify-between gap-2">
            <Badge variant="secondary" className="text-[10px]">
              {tr("Step")}{" "}{tourStep + 1}{" "}{tr("of")}{" "}{stops.length}
            </Badge>
            <Button
              variant="ghost"
              size="sm"
              className="h-7 px-2 text-xs"
              onClick={() => endTour("skipped")}
            >
              {tr("Skip tour")}
            </Button>
          </div>
          <p className="mt-2 text-sm font-semibold">{tr(stop.title)}</p>
          <p className="mt-1 text-xs text-muted-foreground">{tr(stop.body)}</p>
          <div className="mt-3 flex gap-2">
            {tourStep > 0 ? (
              <Button
                variant="outline"
                size="sm"
                className="flex-1"
                onClick={() => {
                  prevTourStep();
                  goToStop(tourStep - 1);
                }}
              >
                {tr("Back")}
              </Button>
            ) : null}
            <Button
              size="sm"
              className="flex-1"
              onClick={() => {
                if (tourStep + 1 >= stops.length) {
                  endTour("done");
                  setChecklistOpen(true);
                } else {
                  nextTourStep();
                  goToStop(tourStep + 1);
                }
              }}
            >
              {tourStep + 1 >= stops.length ? tr("Finish") : tr("Next")}
              <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
            </Button>
          </div>
        </div>
      ) : null}

      {checklistOpen ? (
        <div
          role="dialog"
          aria-label={tr("Getting started checklist")}
          className="pointer-events-auto max-h-[70vh] w-[min(22rem,calc(100vw-2rem))] overflow-y-auto rounded-xl border border-border bg-background p-4 shadow-xl"
        >
          <div className="flex items-start justify-between gap-2">
            <div>
              <p className="text-sm font-semibold">{tr("Getting started")}</p>
              <p className="text-xs text-muted-foreground">
                {done}{" "}{tr("of")}{" "}{tasks.length}{" "}{tr("done")}
              </p>
            </div>
            <Button
              variant="ghost"
              size="icon"
              className="-me-2 -mt-1 size-8"
              aria-label={tr("Close checklist")}
              onClick={() => setChecklistOpen(false)}
            >
              <X className="size-4" aria-hidden />
            </Button>
          </div>

          <div
            className="mt-3 h-1.5 overflow-hidden rounded-full bg-muted"
            role="progressbar"
            aria-valuenow={done}
            aria-valuemin={0}
            aria-valuemax={tasks.length}
          >
            <div
              className="h-full rounded-full bg-primary transition-all"
              style={{ width: `${(done / tasks.length) * 100}%` }}
            />
          </div>

          {allDone ? (
            <div className="mt-3 flex items-start gap-2 rounded-lg border border-primary/20 bg-primary/5 p-3">
              <PartyPopper className="mt-0.5 size-4 text-primary" aria-hidden />
              <p className="text-xs">
                {tr("You're set up. Everything else you need, Dalel can walk you through.")}
              </p>
            </div>
          ) : null}

          <ul className="mt-3 space-y-2">
            {tasks.map((task) => {
              const isDone = completedTasks.includes(task.id);
              return (
                <li
                  key={task.id}
                  className="rounded-lg border border-border p-3 transition-colors hover:bg-muted/40"
                >
                  <div className="flex items-start gap-2">
                    <button
                      type="button"
                      onClick={() => toggleTask(task.id)}
                      aria-pressed={isDone}
                      aria-label={
                        isDone ? `${tr("Mark")} ${task.title} ${tr("not done")}` : `${tr("Mark")} ${task.title} ${tr("done")}`
                      }
                      className={cn(
                        "focus-ring mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-full border",
                        isDone
                          ? "border-primary bg-primary text-primary-foreground"
                          : "border-border text-transparent",
                      )}
                    >
                      <Check className="size-3" aria-hidden />
                    </button>
                    <div className="min-w-0 flex-1">
                      <p
                        className={cn(
                          "text-sm font-medium",
                          isDone && "text-muted-foreground line-through",
                        )}
                      >
                        {tr(task.title)}
                      </p>
                      <p className="mt-0.5 text-xs text-muted-foreground">{tr(task.body)}</p>
                      <Button
                        asChild
                        variant="link"
                        size="sm"
                        className="mt-1 h-auto p-0 text-xs"
                        onClick={() => setChecklistOpen(false)}
                      >
                        <Link to={task.to}>{tr(task.cta)}</Link>
                      </Button>
                    </div>
                  </div>
                </li>
              );
            })}
          </ul>

          {tourStatus !== "running" ? (
            <Button
              variant="outline"
              size="sm"
              className="mt-3 w-full"
              onClick={() => {
                startTour();
                goToStop(0);
              }}
            >
              {tr("Replay the tour")}
            </Button>
          ) : null}
        </div>
      ) : null}

      {!running ? (
        <Button
          type="button"
          variant="outline"
          onClick={() => setChecklistOpen(!checklistOpen)}
          aria-expanded={checklistOpen}
          className="pointer-events-auto gap-2 rounded-full shadow-lg"
        >
          <ListChecks className="size-4" aria-hidden />
          <span className="text-xs">
            {tr("Getting started")}{" "}{done}/{tasks.length}
          </span>
        </Button>
      ) : null}
    </div>
  );
}
