import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { ProjectWorkspaceView } from "@/features/org/project-workspace";

export const Route = createFileRoute("/business/projects/$id")({
  head: () => meta("Project workspace — Ovria business workspace", "Timeline, deliverables, QA, risks, finance and outcome in one place."),
  component: function ProjectRoute() {
    const { id } = Route.useParams();
    return <ProjectWorkspaceView persona="business" id={id} />;
  },
});
