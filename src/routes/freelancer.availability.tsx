import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Panel } from "@/design-system/primitives";
import { VacationEditor } from "@/features/freelancer/growth";
import { FreelancerShell, KeyValue, MetricBar, Section } from "@/features/freelancer/kit";
import { useI18n } from "@/i18n/provider";
import { useAvailability, useSaveAvailability } from "@/hooks/use-freelancer";
import type { AvailabilityPlan } from "@/types/freelancer";

export const Route = createFileRoute("/freelancer/availability")({
  head: () =>
    meta(
      "Availability — USAM freelancer",
      "Weekly availability, capacity, workload, preferred engagements, timezone, vacations and blocked dates.",
    ),
  component: AvailabilityPage,
});

const statuses: AvailabilityPlan["status"][] = ["available", "limited", "booked"];

function AvailabilityPage() {
  const { tr } = useI18n();
  const availability = useAvailability();
  const save = useSaveAvailability();
  const [status, setStatus] = useState<AvailabilityPlan["status"]>("available");
  const [hours, setHours] = useState(0);
  const [weekly, setWeekly] = useState<{ day: string; hours: number }[]>([]);

  useEffect(() => {
    if (!availability.data) return;
    setStatus(availability.data.status);
    setHours(availability.data.hoursPerWeek);
    setWeekly(availability.data.weekly);
  }, [availability.data]);

  return (
    <FreelancerShell title={tr("Availability")} description={tr("Tell the platform when you can work — matching respects it.")}>
      <AsyncState query={availability} skeleton={<GridSkeleton count={3} />}>
        {(data) => (
          <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
            <div className="space-y-6">
              <Section title={tr("Status and weekly hours")}>
                <Panel className="space-y-5">
                  <fieldset className="space-y-2">
                    <legend className="text-sm font-medium">{tr("Current status")}</legend>
                    <div className="flex flex-wrap gap-2">
                      {statuses.map((option) => (
                        <Button
                          key={option}
                          type="button"
                          size="sm"
                          variant={status === option ? "default" : "outline"}
                          aria-pressed={status === option}
                          className="capitalize"
                          onClick={() => setStatus(option)}
                        >
                          {tr(option)}
                        </Button>
                      ))}
                    </div>
                  </fieldset>

                  <div className="space-y-1.5">
                    <Label htmlFor="hours-week">{tr("Hours available each week")}</Label>
                    <Input
                      id="hours-week"
                      type="number"
                      min={0}
                      max={60}
                      value={hours}
                      onChange={(event) => setHours(Number(event.target.value))}
                    />
                    {hours > 60 ? <p className="text-sm text-error">{tr("Keep it under 60 hours a week.")}</p> : null}
                  </div>

                  <div className="grid gap-3 sm:grid-cols-7">
                    {weekly.map((day, index) => (
                      <div key={day.day} className="space-y-1.5">
                        <Label htmlFor={`day-${day.day}`} className="text-xs">
                          {day.day}
                        </Label>
                        <Input
                          id={`day-${day.day}`}
                          type="number"
                          min={0}
                          max={12}
                          value={day.hours}
                          onChange={(event) =>
                            setWeekly((current) =>
                              current.map((item, i) =>
                                i === index ? { ...item, hours: Number(event.target.value) } : item,
                              ),
                            )
                          }
                        />
                      </div>
                    ))}
                  </div>

                  <div className="flex flex-wrap items-center gap-3">
                    <Button
                      disabled={save.isPending || hours > 60}
                      onClick={() => save.mutate({ status, hoursPerWeek: hours, weekly })}
                    >
                      {save.isPending ? tr("Saving…") : tr("Save availability")}
                    </Button>
                    {save.isSuccess ? <p className="text-sm text-success">{tr("Availability updated.")}</p> : null}
                    {save.isError ? (
                      <p className="text-sm text-error">
                        {tr("Saving failed.")}{" "}
                        <Button type="button" variant="link" className="h-auto p-0 align-baseline text-inherit underline" onClick={() => save.reset()}>
                          {tr("Try again")}
                        </Button>
                      </p>
                    ) : null}
                  </div>
                </Panel>
              </Section>

              <Section title={tr("Time away")}>
                <Panel className="space-y-4">
                  <div>
                    <h3 className="mb-2 text-sm font-semibold">{tr("Vacations")}</h3>
                    <VacationEditor
                      vacations={data.vacations}
                      pending={save.isPending}
                      onSave={(next) => save.mutate({ vacations: next })}
                    />
                  </div>
                  <div>
                    <h3 className="text-sm font-semibold">{tr("Blocked dates")}</h3>
                    <div className="mt-2 flex flex-wrap gap-2">
                      {data.blockedDates.map((date) => (
                        <Badge key={date} variant="outline">
                          {date}
                        </Badge>
                      ))}
                    </div>
                  </div>
                </Panel>
              </Section>
            </div>

            <div className="space-y-4">
              <Panel className="space-y-4">
                <MetricBar
                  label={tr("Committed")}
                  value={data.committedHours}
                  max={data.hoursPerWeek}
                  hint={`${data.committedHours}${tr("h of")} ${data.hoursPerWeek}h`}
                />
                <KeyValue items={[{ label: "Timezone", value: data.timezone }]} />
              </Panel>
              <Panel className="space-y-3">
                <h2 className="text-sm font-semibold">{tr("Preferred engagements")}</h2>
                <div className="flex flex-wrap gap-2">
                  {data.preferredEngagements.map((item) => (
                    <Badge key={item} variant="secondary">
                      {tr(item)}
                    </Badge>
                  ))}
                </div>
              </Panel>
            </div>
          </div>
        )}
      </AsyncState>
    </FreelancerShell>
  );
}
