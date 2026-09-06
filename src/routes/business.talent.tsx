import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/business/talent")({
  head: () => meta("External talent — Ovria business workspace", "Individual providers engaged across departments."),
  component: () => (
    <OrgSectionPage
      persona="business"
      sectionKey="talent"
      title="External talent"
      description="Individual providers engaged across departments."
    />
  ),
});
