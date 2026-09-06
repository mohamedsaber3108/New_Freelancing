import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/client/messages")({
  head: () => meta("Messages — Ovria client workspace", "Conversations across every engagement."),
  component: () => (
    <OrgSectionPage
      persona="client"
      sectionKey="messages"
      title="Messages"
      description="Conversations across every engagement."
    />
  ),
});
