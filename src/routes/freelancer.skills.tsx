import { createFileRoute, Link } from "@tanstack/react-router";
import { BadgeCheck } from "lucide-react";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Panel } from "@/design-system/primitives";
import { Bullets, FreelancerShell, MetricBar, Section } from "@/features/freelancer/kit";
import { useSkillRecords } from "@/hooks/use-freelancer";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/freelancer/skills")({
  head: () =>
    meta("Skills — USAM freelancer", "Skill levels, verification, market demand and the rate premium each one carries."),
  component: SkillsPage,
});

function SkillsPage() {
  const tr = useTr();
  const skills = useSkillRecords();

  return (
    <FreelancerShell
      title={tr("Skills")}
      description={tr("Verified skills win better work — and command a higher rate.")}
      actions={
        <Button asChild size="sm" variant="outline">
          <Link to="/freelancer/learning">{tr("Learning plan")}</Link>
        </Button>
      }
    >
      <AsyncState query={skills} skeleton={<GridSkeleton count={4} />} isEmpty={(d) => d.results.length === 0}>
        {(data) => (
          <Section title={tr("Your skills")} description={tr("Demand index is relative to the whole category.")}>
            <div className="grid gap-4 md:grid-cols-2">
              {data.results.map((skill) => (
                <Panel key={skill.id} className="space-y-3">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <h3 className="text-sm font-semibold">{tr(skill.name)}</h3>
                      <p className="text-xs capitalize text-muted-foreground">{tr(skill.level)}</p>
                    </div>
                    {skill.verified ? (
                      <Badge variant="outline" className="gap-1 border-success/40 text-success">
                        <BadgeCheck className="size-3" aria-hidden />
                        {tr("Verified")}
                      </Badge>
                    ) : (
                      <Badge variant="outline">{tr("Unverified")}</Badge>
                    )}
                  </div>
                  <MetricBar label={tr("Market demand")} value={skill.demandIndex} />
                  <p className="text-sm text-muted-foreground">
                    {tr("Rate premium")}{": "}<span className="font-medium text-foreground">+{skill.ratePremiumPct}%</span>
                  </p>
                  <Bullets items={skill.evidence} />
                </Panel>
              ))}
            </div>
          </Section>
        )}
      </AsyncState>
    </FreelancerShell>
  );
}
