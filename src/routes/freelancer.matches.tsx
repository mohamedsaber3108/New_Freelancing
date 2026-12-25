import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect, useState } from "react";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Panel } from "@/design-system/primitives";
import { Bullets, FreelancerShell, Section, money } from "@/features/freelancer/kit";
import { useMatchPreferences, useOpportunityFeed } from "@/hooks/use-freelancer";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/freelancer/matches")({
  head: () =>
    meta(
      "Get matched — USAM freelancer",
      "Set what good work looks like for you and let matching bring the right engagements instead of manual bidding.",
    ),
  component: MatchesPage,
});

const engagementOptions = ["Talent hire", "Service", "Consultation", "Solution", "Team", "Managed outcome", "Retainer"];

function MatchesPage() {
  const tr = useTr();
  const prefs = useMatchPreferences();
  const feed = useOpportunityFeed();
  const [minBudget, setMinBudget] = useState(0);
  const [hours, setHours] = useState(0);
  const [autoMatch, setAutoMatch] = useState(true);
  const [types, setTypes] = useState<string[]>([]);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (!prefs.data) return;
    setMinBudget(prefs.data.minBudget);
    setHours(prefs.data.hoursPerWeek);
    setAutoMatch(prefs.data.autoMatch);
    setTypes(prefs.data.engagementTypes);
  }, [prefs.data]);

  return (
    <FreelancerShell
      title={tr("Get matched")}
      description={tr("Describe the work you want. Matching does the searching.")}
      actions={
        <Button asChild size="sm" variant="outline">
          <Link to="/freelancer/opportunities">{tr("View feed")}</Link>
        </Button>
      }
    >
      <AsyncState query={prefs} skeleton={<GridSkeleton count={2} />}>
        {(data) => (
          <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
            <Section title={tr("Matching preferences")} description={tr("Used to rank every opportunity in your feed.")}>
              <Panel className="space-y-5">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="min-budget">{tr("Minimum budget (USD")}{")"}</Label>
                    <Input
                      id="min-budget"
                      type="number"
                      min={0}
                      value={minBudget}
                      onChange={(event) => {
                        setSaved(false);
                        setMinBudget(Number(event.target.value));
                      }}
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="hours">{tr("Hours available each week")}</Label>
                    <Input
                      id="hours"
                      type="number"
                      min={0}
                      max={60}
                      value={hours}
                      onChange={(event) => {
                        setSaved(false);
                        setHours(Number(event.target.value));
                      }}
                    />
                  </div>
                </div>

                <fieldset className="space-y-2">
                  <legend className="text-sm font-medium">{tr("Engagement types")}</legend>
                  <div className="flex flex-wrap gap-2">
                    {engagementOptions.map((option) => {
                      const active = types.includes(option);
                      return (
                        <Button
                          key={option}
                          type="button"
                          size="sm"
                          variant={active ? "default" : "outline"}
                          aria-pressed={active}
                          onClick={() => {
                            setSaved(false);
                            setTypes((current) =>
                              current.includes(option)
                                ? current.filter((item) => item !== option)
                                : [...current, option],
                            );
                          }}
                        >
                          {tr(option)}
                        </Button>
                      );
                    })}
                  </div>
                </fieldset>

                <div className="flex items-center justify-between gap-3 rounded-lg border border-border p-3">
                  <div>
                    <Label htmlFor="auto-match">{tr("Automatic matching")}</Label>
                    <p className="text-xs text-muted-foreground">
                      {tr("New work arrives in your feed. You still decide on every one.")}
                    </p>
                  </div>
                  <Switch
                    id="auto-match"
                    checked={autoMatch}
                    onCheckedChange={(value) => {
                      setSaved(false);
                      setAutoMatch(value);
                    }}
                  />
                </div>

                <div className="flex items-center gap-3">
                  <Button onClick={() => setSaved(true)}>{tr("Save preferences")}</Button>
                  {saved ? <p className="text-sm text-success">{tr("Preferences saved.")}</p> : null}
                </div>
              </Panel>
            </Section>

            <div className="space-y-4">
              <Panel className="space-y-3">
                <h2 className="text-sm font-semibold">{tr("Industries you work in")}</h2>
                <div className="flex flex-wrap gap-2">
                  {data.industries.map((industry) => (
                    <Badge key={industry} variant="outline">
                      {industry}
                    </Badge>
                  ))}
                </div>
              </Panel>
              <Panel className="space-y-3">
                <h2 className="text-sm font-semibold">{tr("What matching looks at")}</h2>
                <Bullets
                  items={[
                    "Outcomes you have delivered before",
                    "Verified skills and complexity handled",
                    "Availability and current workload",
                    "Client risk signals and payment history",
                  ]}
                />
              </Panel>
              <AsyncState query={feed} skeleton={<GridSkeleton count={1} />}>
                {(list) => (
                  <Panel variant="brand" className="space-y-2">
                    <h2 className="text-sm font-semibold">{list.results.length}{" "}{tr("matched right now")}</h2>
                    <p className="text-sm text-muted-foreground">
                      {tr("Top match is worth up to")}{" "}{money(Math.max(...list.results.map((item) => item.budget.max)))}.
                    </p>
                    <Button asChild size="sm" className="w-full">
                      <Link to="/freelancer/opportunities">{tr("Open the feed")}</Link>
                    </Button>
                  </Panel>
                )}
              </AsyncState>
            </div>
          </div>
        )}
      </AsyncState>
    </FreelancerShell>
  );
}
