import { createFileRoute } from "@tanstack/react-router";

import { CalendarView } from "@/features/platform/calendar";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/calendar")({
  head: () => ({
    meta: [
      { title: headText("Calendar — USAM") },
      { name: "description", content: headText("Meetings, deadlines, milestones, bookings and availability.") },
      { property: "og:title", content: headText("Calendar — USAM") },
      { property: "og:description", content: headText("Meetings, deadlines, milestones, bookings and availability.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: CalendarView,
});
