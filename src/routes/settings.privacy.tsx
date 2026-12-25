import { createFileRoute } from "@tanstack/react-router";

import { PrivacySettingsView } from "@/features/platform/settings-views";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/settings/privacy")({
  head: () => ({
    meta: [
      { title: headText("Privacy — USAM") },
      { name: "description", content: headText("Visibility, data permissions, portfolio permissions and account deletion.") },
      { property: "og:title", content: headText("Privacy — USAM") },
      { property: "og:description", content: headText("Visibility, data permissions, portfolio permissions and account deletion.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: PrivacySettingsView,
});
