import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/client/")({
  head: () => meta("Client dashboard — Ovria client workspace", "Active work, requests, matches, payments and what needs you next."),
  component: () => (
    <OrgSectionPage
      persona="client"
      sectionKey="index"
      title="Client dashboard"
      description="Active work, requests, matches, payments and what needs you next."
    />
  ),
});
