import { createFileRoute } from "@tanstack/react-router";

import { CalendarView } from "@/features/platform/calendar";

export const Route = createFileRoute("/calendar")({
  head: () => ({
    meta: [
      { title: "Calendar — Ovria" },
      { name: "description", content: "Meetings, deadlines, milestones, bookings and availability." },
      { property: "og:title", content: "Calendar — Ovria" },
      { property: "og:description", content: "Meetings, deadlines, milestones, bookings and availability." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: CalendarView,
});
