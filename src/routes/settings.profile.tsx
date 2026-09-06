import { createFileRoute } from "@tanstack/react-router";

import { ProfileSettingsView } from "@/features/platform/settings-views";

export const Route = createFileRoute("/settings/profile")({
  head: () => ({
    meta: [
      { title: "Profile settings — Ovria" },
      { name: "description", content: "Personal data, avatar, bio, skills, languages, location and timezone." },
      { property: "og:title", content: "Profile settings — Ovria" },
      { property: "og:description", content: "Personal data, avatar, bio, skills, languages, location and timezone." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: ProfileSettingsView,
});
