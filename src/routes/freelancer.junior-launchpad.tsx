import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { Check, X } from "lucide-react";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Panel } from "@/design-system/primitives";
import { Bullets, ConfirmAction, FreelancerShell, KeyValue, Section, StatusPill } from "@/features/freelancer/kit";
import { useLaunchpad } from "@/hooks/use-freelancer";

export const Route = createFileRoute("/freelancer/junior-launchpad")({
  head: () =>
    meta("Junior launchpad — Ovria freelancer", "Application, mentor, learning, supervised work and progression."),
  component: LaunchpadPage,
});

function LaunchpadPage() {
  const launchpad = useLaunchpad();
  const [motivation, setMotivation] = useState("");
  const [submitted, setSubmitted] = useState(false);
  const [touched, setTouched] = useState(false);
  const error = motivation.trim().length < 40 ? "Write at least 40 characters so a mentor can judge fit." : null;

  return (
    <FreelancerShell
      title="Junior launchpad"
      description="Supervised real work with a mentor until you can stand on your own."
    >
      <AsyncState query={launchpad} skeleton={<GridSkeleton count={3} />}>
        {(data) => (
          <div className="space-y-8">
            <Panel className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-xs uppercase tracking-[0.08em] text-muted-foreground">Application</p>
                <p className="text-lg font-semibold">{data.stage}</p>
              </div>
              <StatusPill status={data.applicationStatus} />
            </Panel>

            {data.applicationStatus === "not_started" ? (
              <Section title="Apply" description="Tell us where you are and what you want to be trusted with.">
                <Panel className="space-y-4">
                  <div className="space-y-1.5">
                    <Label htmlFor="motivation">Why do you want a mentor?</Label>
                    <Textarea
                      id="motivation"
                      rows={4}
                      value={motivation}
                      aria-invalid={Boolean(touched && error)}
                      onChange={(event) => setMotivation(event.target.value)}
                    />
                    {touched && error ? <p className="text-sm text-error">{error}</p> : null}
                  </div>
                  <ConfirmAction
                    trigger={<Button onClick={() => setTouched(true)} disabled={Boolean(error)}>Submit application</Button>}
                    title="Submit your launchpad application?"
                    description="A mentor reviews your application and your public profile. You can only apply once per quarter."
                    acknowledgement="I understand my profile and portfolio will be reviewed by a mentor."
                    confirmLabel="Submit application"
                    onConfirm={() => setSubmitted(true)}
                  />
                  {submitted ? <p className="text-sm text-success">Application sent. Expect a reply within 5 days.</p> : null}
                </Panel>
              </Section>
            ) : null}

            {data.mentor ? (
              <Section title="Mentor">
                <Panel>
                  <KeyValue
                    items={[
                      { label: "Mentor", value: data.mentor.name },
                      { label: "Role", value: data.mentor.role },
                      { label: "Next session", value: data.mentor.nextSession },
                    ]}
                  />
                </Panel>
              </Section>
            ) : null}

            <div className="grid gap-4 lg:grid-cols-2">
              <Section title="Learning modules">
                <Panel>
                  <ul className="divide-y divide-border">
                    {data.learningModules.map((module) => (
                      <li key={module.title} className="flex items-center justify-between gap-3 py-3 text-sm">
                        <span>{module.title}</span>
                        <StatusPill status={module.status} />
                      </li>
                    ))}
                  </ul>
                </Panel>
              </Section>

              <Section title="Supervised work">
                <Panel>
                  <ul className="divide-y divide-border">
                    {data.supervisedWork.map((item) => (
                      <li key={item.title} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                        <span>{item.title}</span>
                        <span className="text-muted-foreground">reviewed by {item.reviewer}</span>
                        <StatusPill status={item.status} />
                      </li>
                    ))}
                  </ul>
                </Panel>
              </Section>
            </div>

            <Section title="Progression">
              <Panel>
                <ul className="space-y-3 text-sm">
                  {data.progression.map((step) => (
                    <li key={step.level} className="flex items-start gap-3">
                      {step.met ? (
                        <Check className="mt-0.5 size-4 shrink-0 text-success" aria-label="met" />
                      ) : (
                        <X className="mt-0.5 size-4 shrink-0 text-muted-foreground" aria-label="not met" />
                      )}
                      <div>
                        <p className="font-medium">{step.level}</p>
                        <p className="text-muted-foreground">{step.requirement}</p>
                      </div>
                    </li>
                  ))}
                </ul>
              </Panel>
            </Section>

            <Section title="Portfolio evidence">
              <Panel className="space-y-3">
                <Bullets items={data.portfolioEvidence} />
                <Badge variant="outline">Supervised work counts as verified proof</Badge>
              </Panel>
            </Section>
          </div>
        )}
      </AsyncState>
    </FreelancerShell>
  );
}
