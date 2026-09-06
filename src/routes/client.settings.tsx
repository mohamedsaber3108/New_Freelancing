import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/client/settings")({
  head: () => meta("Client settings — Ovria client workspace", "Profile, notifications, billing and privacy."),
  component: () => (
    <OrgSectionPage
      persona="client"
      sectionKey="settings"
      title="Client settings"
      description="Profile, notifications, billing and privacy."
    />
  ),
});
