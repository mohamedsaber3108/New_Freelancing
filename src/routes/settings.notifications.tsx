import { createFileRoute } from "@tanstack/react-router";

import { NotificationPreferencesPanel } from "@/features/platform/notifications";
import { AppShell } from "@/layouts/app-shell";

export const Route = createFileRoute("/settings/notifications")({
  head: () => ({
    meta: [
      { title: "Notification settings — Ovria" },
      { name: "description", content: "Email, push, in-app and SMS-ready alerts, digests and quiet hours." },
      { property: "og:title", content: "Notification settings — Ovria" },
      { property: "og:description", content: "Choose how each kind of update reaches you." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: () => (
    <AppShell title="Notification settings" description="Choose how each kind of update reaches you.">
      <NotificationPreferencesPanel />
    </AppShell>
  ),
});
