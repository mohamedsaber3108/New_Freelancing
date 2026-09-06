import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/client/calendar")({
  head: () => meta("Calendar — Ovria client workspace", "Reviews, meetings and acceptance windows."),
  component: () => (
    <OrgSectionPage
      persona="client"
      sectionKey="calendar"
      title="Calendar"
      description="Reviews, meetings and acceptance windows."
    />
  ),
});
