import { createFileRoute } from "@tanstack/react-router";

import { NotificationsView } from "@/features/platform/notifications";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/notifications")({
  head: () => ({
    meta: [
      { title: headText("Notifications — USAM") },
      { name: "description", content: headText("Every alert grouped by category, with channel preferences.") },
      { property: "og:title", content: headText("Notifications — USAM") },
      { property: "og:description", content: headText("Every alert grouped by category, with channel preferences.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: NotificationsView,
});
