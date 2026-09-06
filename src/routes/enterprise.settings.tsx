import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/enterprise/settings")({
  head: () => meta("Enterprise settings — Ovria workforce OS", "Workspace, security, data residency and policy."),
  component: () => (
    <OrgSectionPage
      persona="enterprise"
      sectionKey="settings"
      title="Enterprise settings"
      description="Workspace, security, data residency and policy."
    />
  ),
});
