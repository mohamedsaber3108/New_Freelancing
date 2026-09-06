import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { ProjectWorkspaceView } from "@/features/org/project-workspace";

export const Route = createFileRoute("/client/projects/$id")({
  head: () => meta("Project workspace — Ovria client workspace", "Timeline, deliverables, QA, risks, finance and outcome in one place."),
  component: function ProjectRoute() {
    const { id } = Route.useParams();
    return <ProjectWorkspaceView persona="client" id={id} />;
  },
});
