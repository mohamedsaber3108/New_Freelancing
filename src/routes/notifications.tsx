import { createFileRoute } from "@tanstack/react-router";

import { NotificationsView } from "@/features/platform/notifications";

export const Route = createFileRoute("/notifications")({
  head: () => ({
    meta: [
      { title: "Notifications — Ovria" },
      { name: "description", content: "Every alert grouped by category, with channel preferences." },
      { property: "og:title", content: "Notifications — Ovria" },
      { property: "og:description", content: "Every alert grouped by category, with channel preferences." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: NotificationsView,
});
