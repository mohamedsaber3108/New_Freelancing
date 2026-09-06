import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { CalendarView } from "@/features/platform/calendar";

export const Route = createFileRoute("/client/calendar")({
  head: () => meta("Calendar — Ovria client workspace", "Meetings, deadlines, milestones and bookings."),
  component: () => <CalendarView persona="client" />,
});
