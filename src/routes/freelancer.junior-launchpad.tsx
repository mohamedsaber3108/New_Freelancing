import { createFileRoute, Link } from "@tanstack/react-router";
import { Check, X } from "lucide-react";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import { Panel } from "@/design-system/primitives";
import { Bullets, FreelancerShell, MetricBar, Section } from "@/features/freelancer/kit";
import { STEP_LABEL, STAGE_LABEL, TEMPLATE_TEXT, PROGRESSION_LABEL } from "@/features/freelancer/launchpad-text";
import { useLaunchpad } from "@/hooks/use-freelancer";
import { useI18n } from "@/i18n/provider";

export const Route = createFileRoute("/freelancer/junior-launchpad")({
  head: () =>
    meta(
      "Junior launchpad — USAM freelancer",
      "Guided first steps, starter Quick Service templates and your progress toward a first delivered project.",
    ),
  component: LaunchpadPage,
});

function LaunchpadPage() {
  const { tr } = useI18n();
  const launchpad = useLaunchpad();

  return (
    <FreelancerShell
      title="Junior launchpad"
      description="Your first steps on USAM, based on what is in your profile today."
    >
      <AsyncState query={launchpad} skeleton={<GridSkeleton count={3} />}>
        {(data) => (
          <div className="space-y-8">
            <Panel className="space-y-3">
              <p className="text-xs uppercase tracking-[0.08em] text-muted-foreground">{tr("Where you are")}</p>
              <p className="text-lg font-semibold">{tr(STAGE_LABEL[data.stage] ?? "Getting started")}</p>
              <MetricBar label={tr("Profile strength")} value={data.profileScore} hint={`${data.profileScore} / 100`} />
            </Panel>

            {data.steps.length > 0 ? (
              <Section title={tr("Your first steps")} description={tr("Each one is checked against your real profile.")}>
                <Panel>
                  <ul className="divide-y divide-border">
                    {data.steps.map((step) => (
                      <li key={step.id} className="flex items-center justify-between gap-3 py-3 text-sm">
                        <span className="flex items-center gap-2">
                          {step.done ? (
                            <Check className="size-4 text-success" aria-label={tr("Done")} />
                          ) : (
                            <X className="size-4 text-muted-foreground" aria-label={tr("To do")} />
                          )}
                          {tr(STEP_LABEL[step.id] ?? step.id)}
                        </span>
                        {step.done ? null : (
                          <Button asChild size="sm" variant="outline">
                            <Link to={step.href as never}>{tr("Open")}</Link>
                          </Button>
                        )}
                      </li>
                    ))}
                  </ul>
                </Panel>
              </Section>
            ) : null}

            <Section
              title={tr("Starter Quick Services")}
              description={tr("Start a service from a template and set your own price.")}
            >
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {data.quickServiceTemplates.map((id) => {
                  const text = TEMPLATE_TEXT[id];
                  return (
                    <Panel key={id} className="space-y-2">
                      <h3 className="text-sm font-semibold">{tr(text?.title ?? id)}</h3>
                      <p className="text-sm text-muted-foreground">{tr(text?.body ?? "")}</p>
                      <Button asChild size="sm" variant="outline">
                        <Link to="/freelancer/services/new" search={{ template: id } as never}>
                          {tr("Start from this")}
                        </Link>
                      </Button>
                    </Panel>
                  );
                })}
              </div>
            </Section>

            <div className="grid gap-4 lg:grid-cols-2">
              <Section title={tr("Mentor and peer review")}>
                <Panel className="text-sm text-muted-foreground">
                  {data.mentor ? data.mentor.name : tr("No mentor or peer reviewer is assigned to your account.")}
                </Panel>
              </Section>
              <Section title={tr("Supervised work")}>
                <Panel className="text-sm text-muted-foreground">
                  {data.supervisedWork.length === 0
                    ? tr("You have no supervised work.")
                    : data.supervisedWork.map((w) => w.title).join(", ")}
                </Panel>
              </Section>
            </div>

            <Section title={tr("Progress")}>
              <Panel>
                <ul className="space-y-3 text-sm">
                  {data.progression.map((step) => (
                    <li key={step.level} className="flex items-start gap-3">
                      {step.met ? (
                        <Check className="mt-0.5 size-4 shrink-0 text-success" aria-label={tr("Done")} />
                      ) : (
                        <X className="mt-0.5 size-4 shrink-0 text-muted-foreground" aria-label={tr("To do")} />
                      )}
                      <p className={step.met ? "font-medium" : "text-muted-foreground"}>
                        {tr(PROGRESSION_LABEL[step.level] ?? step.requirement)}
                      </p>
                    </li>
                  ))}
                </ul>
              </Panel>
            </Section>

            <Section title={tr("Portfolio evidence")}>
              <Panel className="space-y-3">
                {data.portfolioEvidence.length === 0 ? (
                  <p className="text-sm text-muted-foreground">{tr("Your portfolio is empty.")}</p>
                ) : (
                  <Bullets items={data.portfolioEvidence} />
                )}
              </Panel>
            </Section>
          </div>
        )}
      </AsyncState>
    </FreelancerShell>
  );
}
