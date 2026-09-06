import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/business/private-talent")({
  head: () => meta("Private talent network — Ovria business workspace", "Your reserved bench across departments."),
  component: () => (
    <OrgSectionPage
      persona="business"
      sectionKey="private-talent"
      title="Private talent network"
      description="Your reserved bench across departments."
    />
  ),
});
