import { createFileRoute } from "@tanstack/react-router";

import { NotificationPreferencesPanel } from "@/features/platform/notifications";
import { AppShell } from "@/layouts/app-shell";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/settings/notifications")({
  head: () => ({
    meta: [
      { title: headText("Notification settings — USAM") },
      { name: "description", content: headText("Email, push, in-app and SMS-ready alerts, digests and quiet hours.") },
      { property: "og:title", content: headText("Notification settings — USAM") },
      { property: "og:description", content: headText("Choose how each kind of update reaches you.") },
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
