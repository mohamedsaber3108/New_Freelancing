import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/client/private-pool")({
  head: () => meta("Private pool — Ovria client workspace", "Providers reserved for your organisation."),
  component: () => (
    <OrgSectionPage
      persona="client"
      sectionKey="private-pool"
      title="Private pool"
      description="Providers reserved for your organisation."
    />
  ),
});
