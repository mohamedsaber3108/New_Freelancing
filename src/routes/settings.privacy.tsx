import { createFileRoute } from "@tanstack/react-router";

import { PrivacySettingsView } from "@/features/platform/settings-views";

export const Route = createFileRoute("/settings/privacy")({
  head: () => ({
    meta: [
      { title: "Privacy — USAM" },
      { name: "description", content: "Visibility, data permissions, portfolio permissions and account deletion." },
      { property: "og:title", content: "Privacy — USAM" },
      { property: "og:description", content: "Visibility, data permissions, portfolio permissions and account deletion." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: PrivacySettingsView,
});
