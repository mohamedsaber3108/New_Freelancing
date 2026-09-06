import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/business/settings")({
  head: () => meta("Business settings — Ovria business workspace", "Workspace, policy, billing and security."),
  component: () => (
    <OrgSectionPage
      persona="business"
      sectionKey="settings"
      title="Business settings"
      description="Workspace, policy, billing and security."
    />
  ),
});
