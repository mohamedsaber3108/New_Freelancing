import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/business/approvals")({
  head: () => meta("Approvals — Ovria business workspace", "Everything waiting on a decision, and who owns it."),
  component: () => (
    <OrgSectionPage
      persona="business"
      sectionKey="approvals"
      title="Approvals"
      description="Everything waiting on a decision, and who owns it."
    />
  ),
});
