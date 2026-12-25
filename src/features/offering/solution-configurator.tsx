/** Reshape a solution and watch cost, timeline, team and risk respond. */
import { useMemo, useState } from "react";
import { AlertTriangle, Clock, Users } from "lucide-react";

import { Panel, Text } from "@/design-system/primitives";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";
import { Slider } from "@/components/ui/slider";
import { Textarea } from "@/components/ui/textarea";
import { cn } from "@/lib/utils";
import type { SolutionOffering } from "@/types/offering";
import { useTr } from "@/i18n/provider";

type Scope = "focused" | "standard" | "comprehensive";
type Priority = "cost" | "balanced" | "speed";

const scopeCopy: Record<Scope, { label: string; body: string; factor: number; weeks: number }> = {
  focused: { label: "Focused", body: "One outcome, smallest credible path.", factor: 0.7, weeks: -3 },
  standard: { label: "Standard", body: "The recommended plan as written.", factor: 1, weeks: 0 },
  comprehensive: { label: "Comprehensive", body: "Adds enablement, rollout and reporting.", factor: 1.35, weeks: 4 },
};

const priorityCopy: Record<Priority, { label: string; costFactor: number; weekFactor: number; note: string }> = {
  cost: { label: "Protect budget", costFactor: 0.88, weekFactor: 1.3, note: "Smaller team, longer calendar." },
  balanced: { label: "Balanced", costFactor: 1, weekFactor: 1, note: "The default trade-off." },
  speed: { label: "Protect the date", costFactor: 1.28, weekFactor: 0.7, note: "More people in parallel, higher coordination risk." },
};

export function SolutionConfigurator({ solution }: { solution: SolutionOffering }) {
  const tr = useTr();
  const [scope, setScope] = useState<Scope>("standard");
  const [priority, setPriority] = useState<Priority>("balanced");
  const [teamSize, setTeamSize] = useState(
    solution.roles.reduce((sum, role) => sum + role.count, 0),
  );
  const [services, setServices] = useState<string[]>(solution.includedServices.map((s) => s.id));
  const [addons, setAddons] = useState<string[]>([]);
  const [requirements, setRequirements] = useState("");

  const baseTeam = solution.roles.reduce((sum, role) => sum + role.count, 0);

  const result = useMemo(() => {
    const scopeConf = scopeCopy[scope];
    const priorityConf = priorityCopy[priority];
    const serviceCost = solution.includedServices
      .filter((service) => services.includes(service.id))
      .reduce((sum, service) => sum + service.price.amount, 0);
    const addonCost = solution.addons
      .filter((addon) => addons.includes(addon.id))
      .reduce((sum, addon) => sum + addon.price.amount, 0);

    const teamFactor = 0.75 + (teamSize / Math.max(1, baseTeam)) * 0.25;
    const cost = Math.round(
      (solution.pricing.base.amount * scopeConf.factor * teamFactor + serviceCost * 0.35 + addonCost) *
        priorityConf.costFactor,
    );
    const weeks = Math.max(
      3,
      Math.round(
        (solution.timelineWeeks + scopeConf.weeks) * priorityConf.weekFactor * (baseTeam / Math.max(1, teamSize)),
      ),
    );

    const risks: { label: string; severity: "low" | "medium" | "high" }[] = [];
    if (priority === "speed" && teamSize > baseTeam)
      risks.push({ label: tr("Parallel workstreams raise coordination risk"), severity: "medium" });
    if (priority === "cost") risks.push({ label: tr("Longer calendar keeps the problem live for longer"), severity: "medium" });
    if (teamSize < baseTeam)
      risks.push({ label: tr("Below the recommended team — key roles are shared"), severity: "high" });
    if (scope === "comprehensive")
      risks.push({ label: tr("Wider scope needs more of your team's time"), severity: "low" });
    if (services.length < solution.includedServices.length)
      risks.push({ label: tr("Removed services leave part of the outcome unowned"), severity: "medium" });
    if (risks.length === 0) risks.push({ label: tr("Configuration matches the recommended plan"), severity: "low" });

    const deliverables = solution.milestones
      .slice(0, scope === "focused" ? 3 : 4)
      .flatMap((milestone) => milestone.deliverables);

    return { cost, weeks, risks, deliverables, priorityNote: priorityConf.note };
  }, [scope, priority, teamSize, services, addons, solution, baseTeam]);

  const toggle = (list: string[], setList: (next: string[]) => void, id: string) =>
    setList(list.includes(id) ? list.filter((entry) => entry !== id) : [...list, id]);

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_22rem]">
      <div className="space-y-6">
        <Panel padding="lg" className="space-y-5">
          <div className="space-y-2">
            <Text token="label">{tr("Scope")}</Text>
            <div className="grid gap-3 sm:grid-cols-3">
              {(Object.keys(scopeCopy) as Scope[]).map((option) => (
                <button
                  key={option}
                  type="button"
                  aria-pressed={scope === option}
                  onClick={() => setScope(option)}
                  className={cn(
                    "focus-ring rounded-xl border p-4 text-start text-sm transition-colors",
                    scope === option ? "border-primary bg-primary/5" : "border-border hover:border-primary/40",
                  )}
                >
                  <span className="block font-medium">{tr(scopeCopy[option].label)}</span>
                  <span className="block text-xs text-muted-foreground">{tr(scopeCopy[option].body)}</span>
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <Text token="label">{tr("Priority")}</Text>
            <div className="flex flex-wrap gap-2">
              {(Object.keys(priorityCopy) as Priority[]).map((option) => (
                <Button
                  key={option}
                  type="button"
                  size="sm"
                  variant={priority === option ? "default" : "outline"}
                  aria-pressed={priority === option}
                  onClick={() => setPriority(option)}
                >
                  {tr(priorityCopy[option].label)}
                </Button>
              ))}
            </div>
            <p className="text-xs text-muted-foreground">{result.priorityNote}</p>
          </div>

          <div className="space-y-2">
            <Label htmlFor="team-size">{tr("Team size")}{" — "}{teamSize}{" "}{tr("people")}</Label>
            <Slider
              id="team-size"
              aria-label={tr("Team size")}
              value={[teamSize]}
              min={2}
              max={Math.max(baseTeam + 4, 8)}
              step={1}
              onValueChange={([next]) => setTeamSize(next ?? baseTeam)}
            />
            <p className="text-xs text-muted-foreground">{tr("Recommended team")}{": "}{baseTeam}{" "}{tr("people.")}</p>
          </div>

          <div className="space-y-2">
            <Text token="label">{tr("Included services")}</Text>
            <div className="grid gap-2 sm:grid-cols-2">
              {solution.includedServices.map((service) => (
                <label key={service.id} className="flex cursor-pointer items-center gap-3 rounded-lg border border-border p-3 text-sm">
                  <Checkbox
                    checked={services.includes(service.id)}
                    onCheckedChange={() => toggle(services, setServices, service.id)}
                    aria-label={tr(service.title)}
                  />
                  <span className="flex-1">{tr(service.title)}</span>
                  <span className="text-xs text-muted-foreground">
                    ${service.price.amount.toLocaleString()}
                  </span>
                </label>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <Text token="label">{tr("Optional add-ons")}</Text>
            <div className="grid gap-2 sm:grid-cols-2">
              {solution.addons.map((addon) => (
                <label key={addon.id} className="flex cursor-pointer items-start gap-3 rounded-lg border border-border p-3 text-sm">
                  <Checkbox
                    checked={addons.includes(addon.id)}
                    onCheckedChange={() => toggle(addons, setAddons, addon.id)}
                    aria-label={tr(addon.label)}
                  />
                  <span>
                    <span className="block font-medium">{tr(addon.label)}</span>
                    <span className="block text-xs text-muted-foreground">{tr(addon.description)}</span>
                    <span className="block text-xs">+${addon.price.amount.toLocaleString()}</span>
                  </span>
                </label>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <Label htmlFor="solution-requirements">{tr("Requirements and constraints")}</Label>
            <Textarea
              id="solution-requirements"
              rows={4}
              value={requirements}
              onChange={(event) => setRequirements(event.target.value)}
              placeholder={tr("Deadlines, compliance rules, systems that cannot change, who signs off.")}
            />
          </div>
        </Panel>
      </div>

      <Panel padding="lg" className="h-fit space-y-5 lg:sticky lg:top-32" aria-live="polite">
        <div>
          <Text token="label">{tr("Estimated cost")}</Text>
          <p className="text-3xl font-semibold tracking-[-0.02em]">${result.cost.toLocaleString()}</p>
          <p className="text-xs text-muted-foreground">{solution.pricing.model}</p>
        </div>
        <div className="grid grid-cols-2 gap-3 text-sm">
          <div className="rounded-lg bg-muted/50 p-3">
            <p className="inline-flex items-center gap-1.5 text-xs text-muted-foreground">
              <Clock className="size-3.5" aria-hidden />
              {tr("Timeline")}
            </p>
            <p className="font-semibold">{result.weeks}{" "}{tr("weeks")}</p>
          </div>
          <div className="rounded-lg bg-muted/50 p-3">
            <p className="inline-flex items-center gap-1.5 text-xs text-muted-foreground">
              <Users className="size-3.5" aria-hidden />
              {tr("Team")}
            </p>
            <p className="font-semibold">{teamSize}{" "}{tr("people")}</p>
          </div>
        </div>
        <div className="space-y-2">
          <Text token="label">{tr("Deliverables")}</Text>
          <div className="flex flex-wrap gap-1.5">
            {result.deliverables.slice(0, 6).map((item) => (
              <Badge key={item} variant="secondary" className="text-[11px]">
                {tr(item)}
              </Badge>
            ))}
          </div>
        </div>
        <div className="space-y-2">
          <Text token="label">{tr("Risks at this configuration")}</Text>
          <ul className="space-y-2 text-xs">
            {result.risks.map((risk) => (
              <li key={risk.label} className="flex gap-2">
                <AlertTriangle
                  className={cn(
                    "mt-0.5 size-3.5 shrink-0",
                    risk.severity === "high" ? "text-error" : risk.severity === "medium" ? "text-warning" : "text-muted-foreground",
                  )}
                  aria-hidden
                />
                <span>{tr(risk.label)}</span>
              </li>
            ))}
          </ul>
        </div>
        <div className="grid gap-2">
          <Button type="button" size="lg">
            {tr("Request this configuration")}
          </Button>
          <Button type="button" variant="outline">
            {tr("Talk it through with an expert")}
          </Button>
        </div>
      </Panel>
    </div>
  );
}
