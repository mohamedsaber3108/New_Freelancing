import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/business/projects/")({
  head: () => meta("Projects — Ovria business workspace", "Delivery across departments and vendors."),
  component: () => (
    <OrgSectionPage
      persona="business"
      sectionKey="projects"
      title="Projects"
      description="Delivery across departments and vendors."
    />
  ),
});
