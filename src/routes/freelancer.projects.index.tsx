import { createFileRoute, Link } from "@tanstack/react-router";

import { MoneyAmount } from "@/design-system/money-amount";
import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Panel } from "@/design-system/primitives";
import { FreelancerShell, KeyValue, MetricBar, StatusPill, money } from "@/features/freelancer/kit";
import { useFreelancerProjects } from "@/hooks/use-freelancer";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/freelancer/projects/")({
  head: () =>
    meta("Projects — USAM freelancer", "Active delivery with milestones, health, outcome targets and payment progress."),
  component: ProjectsPage,
});

function ProjectsPage() {
  const tr = useTr();
  const projects = useFreelancerProjects();
  return (
    <FreelancerShell title={tr("Projects")} description={tr("Delivery, milestones and money in one view.")}>
      <AsyncState
        query={projects}
        skeleton={<GridSkeleton count={3} />}
        isEmpty={(data) => data.results.length === 0}
      >
        {(data) => (
          <div className="grid gap-4 lg:grid-cols-2">
            {data.results.map((project) => (
              <Panel key={project.id} className="space-y-4">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <Link
                      to="/freelancer/projects/$id"
                      params={{ id: project.id }}
                      className="text-base font-semibold hover:underline"
                    >
                      {project.name}
                    </Link>
                    <p className="text-sm text-muted-foreground">{project.client}</p>
                  </div>
                  <div className="flex flex-col items-end gap-1">
                    <StatusPill status={project.state} />
                    <Badge variant="outline">{tr(project.health.replace("_", " "))}</Badge>
                  </div>
                </div>
                <MetricBar label={tr("Progress")} value={project.progress} />
                <KeyValue
                  items={[
                    { label: "Budget", value: <MoneyAmount amount={project.budget} currency="USD" maximumFractionDigits={0} /> },
                    { label: "Paid", value: <MoneyAmount amount={project.paid} currency="USD" maximumFractionDigits={0} /> },
                    { label: "Started", value: project.startedAt },
                    { label: "Due", value: project.dueAt },
                  ]}
                />
              </Panel>
            ))}
          </div>
        )}
      </AsyncState>
    </FreelancerShell>
  );
}
