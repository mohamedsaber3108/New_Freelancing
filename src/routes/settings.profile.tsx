import { createFileRoute } from "@tanstack/react-router";

import { ProfileSettingsView } from "@/features/platform/settings-views";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/settings/profile")({
  head: () => ({
    meta: [
      { title: headText("Profile settings — USAM") },
      { name: "description", content: headText("Personal data, avatar, bio, skills, languages, location and timezone.") },
      { property: "og:title", content: headText("Profile settings — USAM") },
      { property: "og:description", content: headText("Personal data, avatar, bio, skills, languages, location and timezone.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: ProfileSettingsView,
});
