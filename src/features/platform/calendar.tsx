/** Calendar with month/week/day/agenda views, availability and bookings. */
import { CalendarDays } from "lucide-react";
import { useMemo, useState } from "react";

import { AsyncState, CardSkeleton, EmptyState } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Panel, Text } from "@/design-system/primitives";
import { DataTable, Section, StatusPill } from "@/features/org/kit";
import { PlatformSurface, type SurfacePersona } from "@/features/platform/surface";
import { useCalendar } from "@/hooks/use-platform";
import { cn } from "@/lib/utils";
import type { CalendarEvent } from "@/types/platform";
import { useTr } from "@/i18n/provider";

type ViewMode = "month" | "week" | "day" | "agenda";

const MODES: ViewMode[] = ["month", "week", "day", "agenda"];

const kindTone: Record<CalendarEvent["kind"], string> = {
  meeting: "border-primary/40 text-primary",
  deadline: "border-error/40 text-error",
  milestone: "border-success/40 text-success",
  booking: "border-warning/40 text-warning",
  availability: "border-border text-muted-foreground",
  event: "border-border text-muted-foreground",
};

export function CalendarView({ persona }: { persona?: SurfacePersona }) {
  const tr = useTr();
  const calendar = useCalendar();
  const [mode, setMode] = useState<ViewMode>("month");
  const [selected, setSelected] = useState<string | null>(null);

  return (
    <PlatformSurface
      persona={persona}
      title={tr("Calendar")}
      description={tr("Meetings, deadlines, milestones, bookings and your availability in one place.")}
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {MODES.map((option) => (
            <Button
              key={option}
              size="sm"
              variant={mode === option ? "default" : "outline"}
              onClick={() => setMode(option)}
              aria-pressed={mode === option}
              className="capitalize"
            >
              {tr(option[0]!.toUpperCase() + option.slice(1))}
            </Button>
          ))}
        </div>
        <Badge variant="outline" className="gap-1">
          <CalendarDays className="size-3.5" aria-hidden />
          {calendar.data?.month ?? "—"}
        </Badge>
      </div>

      <AsyncState query={calendar} skeleton={<CardSkeleton rows={6} />}>
        {(data) => {
          const day = selected ?? data.today;
          const eventsFor = (date: string) => data.events.filter((event) => event.date === date);
          const dayList = eventsFor(day);
          const weekDays = uniqueDates(data.events).slice(0, 7);

          return (
            <div className="space-y-8">
              {mode === "month" ? (
                <MonthGrid data={data} onPick={setSelected} selected={day} />
              ) : null}

              {mode === "week" ? (
                <div className="grid gap-3 md:grid-cols-3 xl:grid-cols-4">
                  {weekDays.map((date) => (
                    <Panel key={date} className="space-y-2">
                      <Text token="label">{date}</Text>
                      {eventsFor(date).map((event) => (
                        <EventRow key={event.id} event={event} />
                      ))}
                    </Panel>
                  ))}
                </div>
              ) : null}

              {mode === "day" ? (
                <Section title={`${tr("Day view")} — ${day}`}>
                  {dayList.length ? (
                    <div className="space-y-3">
                      {dayList.map((event) => (
                        <EventRow key={event.id} event={event} detailed />
                      ))}
                    </div>
                  ) : (
                    <EmptyState title={tr("Nothing scheduled")} body={tr("Pick another day from the month view.")} />
                  )}
                </Section>
              ) : null}

              {mode === "agenda" ? (
                <Section title={tr("Agenda")}>
                  <div className="space-y-3">
                    {data.events.map((event) => (
                      <EventRow key={event.id} event={event} detailed showDate />
                    ))}
                  </div>
                </Section>
              ) : null}

              <Section title={tr("Availability")} description={tr("What you are offering to clients this week.")}>
                <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
                  {data.availability.map((slot) => (
                    <Panel key={slot.day} className="space-y-1">
                      <Text token="label">{slot.day}</Text>
                      <p className="text-sm">{slot.hours}</p>
                      <StatusPill status={slot.status} />
                    </Panel>
                  ))}
                </div>
              </Section>

              <Section title={tr("Bookings")}>
                <DataTable
                  columns={["Booking", "With", "When"]}
                  rows={data.bookings.map((booking) => ({
                    id: booking.id,
                    cells: [booking.title, booking.with, booking.at],
                    status: booking.status,
                  }))}
                  emptyLabel={tr("No bookings yet.")}
                />
              </Section>
            </div>
          );
        }}
      </AsyncState>
    </PlatformSurface>
  );
}

function uniqueDates(events: CalendarEvent[]) {
  return Array.from(new Set(events.map((event) => event.date))).sort();
}

function MonthGrid({
  data,
  selected,
  onPick,
}: {
  data: { month: string; today: string; events: CalendarEvent[] };
  selected: string;
  onPick: (date: string) => void;
}) {
  const tr = useTr();
  const days = useMemo(() => {
    const base = data.today;
    const [year, month] = base.split("-");
    const total = new Date(Number(year), Number(month), 0).getDate();
    return Array.from({ length: total }, (_, index) => `${year}-${month}-${String(index + 1).padStart(2, "0")}`);
  }, [data.today]);

  return (
    <div className="grid grid-cols-7 gap-2">
      {days.map((date) => {
        const dayEvents = data.events.filter((event) => event.date === date);
        return (
          <button
            key={date}
            type="button"
            onClick={() => onPick(date)}
            aria-current={date === selected}
            className={cn(
              "min-h-20 rounded-lg border border-border p-2 text-start text-xs transition-colors hover:border-primary/50",
              date === selected && "border-primary bg-primary/5",
              date === data.today && "ring-1 ring-primary/40",
            )}
          >
            <span className="font-medium">{Number(date.slice(-2))}</span>
            <ul className="mt-1 space-y-1">
              {dayEvents.slice(0, 2).map((event) => (
                <li key={event.id} className="truncate text-[11px] text-muted-foreground">
                  {event.start} {tr(event.title)}
                </li>
              ))}
              {dayEvents.length > 2 ? (
                <li className="text-[11px] text-primary">+{dayEvents.length - 2}{" "}{tr("more")}</li>
              ) : null}
            </ul>
          </button>
        );
      })}
    </div>
  );
}

function EventRow({
  event,
  detailed,
  showDate,
}: {
  event: CalendarEvent;
  detailed?: boolean;
  showDate?: boolean;
}) {
  const tr = useTr();
  return (
    <Panel className="space-y-1">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm font-medium">{tr(event.title)}</p>
        <Badge variant="outline" className={cn("capitalize", kindTone[event.kind])}>
          {tr(event.kind)}
        </Badge>
      </div>
      <p className="text-xs text-muted-foreground">
        {showDate ? `${event.date} · ` : ""}
        {event.start}–{event.end} · {event.location}
      </p>
      {detailed ? (
        <>
          <p className="text-sm text-muted-foreground">{event.note}</p>
          {event.attendees.length ? (
            <p className="text-xs text-muted-foreground">{tr("With")}{" "}{event.attendees.join(", ")}</p>
          ) : null}
          {event.project ? <Badge variant="secondary">{event.project}</Badge> : null}
        </>
      ) : null}
    </Panel>
  );
}
