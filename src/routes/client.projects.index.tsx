import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { FundedProjectPanel } from "@/features/engagement/funded-project-panel";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/client/projects/")({
  head: () => meta("Projects — USAM client workspace", "Shared workspaces with your providers."),
  component: () => (
    <OrgSectionPage
      persona="client"
      sectionKey="projects"
      title="Projects"
      description="Shared workspaces with your providers."
    >
      <FundedProjectPanel />
    </OrgSectionPage>
  ),
});
