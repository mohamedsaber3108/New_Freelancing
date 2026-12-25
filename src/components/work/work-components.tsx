import {
  AlertOctagon,
  CalendarDays,
  CheckCircle2,
  CircleDashed,
  FileText,
  Loader2,
  Sparkles,
  User,
} from "lucide-react";

import { fadeUp, stagger } from "@/animations/presets";
import { useMotionVariants } from "@/animations/use-reduced-motion";
import { motion } from "motion/react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { EngagementBadge, Panel, PriceDisplay } from "@/design-system/primitives";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";
import type {
  ActivityItem,
  Contract,
  HealthLevel,
  Milestone,
  Project,
  ProjectStatus,
  Task,
} from "@/types";
import { useTr } from "@/i18n/provider";

const statusCopy: Record<ProjectStatus, string> = {
  discovery: "Discovery",
  scoping: "Scoping",
  contracting: "Contracting",
  funding: "Funding",
  execution: "Execution",
  qa: "QA",
  review: "Client review",
  accepted: "Accepted",
  closed: "Closed",
};

export function ProjectStatusBadge({ status }: { status: ProjectStatus }) {
  return <Badge variant="secondary">{statusCopy[status]}</Badge>;
}

const healthCopy: Record<HealthLevel, { label: string; className: string }> = {
  healthy: { label: "Healthy", className: "border-success/30 bg-success/10 text-success" },
  at_risk: { label: "At risk", className: "border-warning/30 bg-warning/10 text-warning" },
  critical: { label: "Critical", className: "border-error/30 bg-error/10 text-error" },
};

export function ProjectHealth({ level }: { level: HealthLevel }) {
  const tr = useTr();
  const config = healthCopy[level];
  return (
    <Badge variant="outline" className={cn("gap-1", config.className)}>
      <Sparkles className="size-3" aria-hidden />
      {tr("AI health")}{": "}{tr(config.label)}
    </Badge>
  );
}

export function ProjectHeader({ project }: { project: Project }) {
  const { tr, formatDate } = useI18n();
  return (
    <Panel variant="glass" padding="lg" className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <ProjectStatusBadge status={project.status} />
            <EngagementBadge type={project.engagementType} />
            <ProjectHealth level={project.health} />
          </div>
          <h1 className="text-2xl font-semibold tracking-[-0.02em]">{project.name}</h1>
          <p className="text-sm text-muted-foreground">
            {project.client} · {formatDate(project.startDate)} → {formatDate(project.endDate)}
          </p>
        </div>
        <div className="text-end">
          <PriceDisplay price={project.budget} size="lg" />
          <p className="text-xs text-muted-foreground">
            {tr("Spent")}{" "}
            {new Intl.NumberFormat("en-US", {
              style: "currency",
              currency: project.spent.currency,
              maximumFractionDigits: 0,
            }).format(project.spent.amount)}
          </p>
        </div>
      </div>
      <div className="space-y-1.5">
        <div className="flex justify-between text-xs text-muted-foreground">
          <span>{tr("Delivery progress")}</span>
          <span>{project.progress}%</span>
        </div>
        <Progress value={project.progress} aria-label={tr("Delivery progress")} />
      </div>
    </Panel>
  );
}

export function OutcomeTracker({ project }: { project: Project }) {
  const tr = useTr();
  return (
    <Panel className="space-y-3">
      <p className="text-xs font-medium uppercase tracking-[0.08em] text-muted-foreground">
        {tr("Outcome")}
      </p>
      <p className="text-sm font-medium">{project.outcome}</p>
      <Progress value={project.outcomeProgress} aria-label={tr("Outcome progress")} />
      <p className="text-xs text-muted-foreground">
        {project.outcomeProgress}{"% "}{tr("toward verified acceptance")}
      </p>
    </Panel>
  );
}

const milestoneIcon = {
  pending: CircleDashed,
  in_progress: Loader2,
  submitted: FileText,
  approved: CheckCircle2,
  blocked: AlertOctagon,
} as const;

export function MilestoneTimeline({ milestones }: { milestones: Milestone[] }) {
  const { tr, formatDate } = useI18n();
  const variants = useMotionVariants(stagger(0.05));
  const item = useMotionVariants(fadeUp);
  return (
    <motion.ol initial="hidden" animate="visible" variants={variants} className="space-y-3">
      {milestones.map((milestone) => {
        const Icon = milestoneIcon[milestone.status];
        return (
          <motion.li key={milestone.id} variants={item}>
            <Panel className="flex flex-wrap items-center gap-4">
              <span
                className={cn(
                  "grid size-9 shrink-0 place-items-center rounded-full",
                  milestone.status === "approved" && "bg-success/12 text-success",
                  milestone.status === "in_progress" && "bg-primary/12 text-primary",
                  milestone.status === "blocked" && "bg-error/12 text-error",
                  (milestone.status === "pending" || milestone.status === "submitted") &&
                    "bg-muted text-muted-foreground",
                )}
              >
                <Icon className="size-4" aria-hidden />
              </span>
              <div className="min-w-40 flex-1 space-y-1">
                <p className="text-sm font-medium">{tr(milestone.title)}</p>
                <p className="text-xs text-muted-foreground">{tr("Due")}{" "}{formatDate(milestone.dueDate)}</p>
                <Progress value={milestone.progress} aria-label={`${milestone.title} ${tr("progress")}`} />
              </div>
              <div className="text-end">
                <PriceDisplay price={milestone.amount} size="sm" />
                <p className="text-xs text-muted-foreground capitalize">
                  {tr(milestone.status.replace("_", " "))}
                </p>
              </div>
            </Panel>
          </motion.li>
        );
      })}
    </motion.ol>
  );
}

const columns: { id: Task["status"]; label: string }[] = [
  { id: "backlog", label: "Backlog" },
  { id: "in_progress", label: "In progress" },
  { id: "review", label: "Review" },
  { id: "done", label: "Done" },
];

export function TaskBoard({ tasks }: { tasks: Task[] }) {
  const tr = useTr();
  return (
    <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
      {columns.map((column) => {
        const items = tasks.filter((t) => t.status === column.id);
        return (
          <div key={column.id} className="space-y-2 rounded-xl bg-muted/40 p-3">
            <div className="flex items-center justify-between px-1">
              <p className="text-xs font-semibold uppercase tracking-[0.08em] text-muted-foreground">
                {tr(column.label)}
              </p>
              <span className="text-xs text-muted-foreground">{items.length}</span>
            </div>
            {items.length === 0 ? (
              <p className="rounded-lg border border-dashed border-border px-3 py-6 text-center text-xs text-muted-foreground">
                {tr("No tasks")}
              </p>
            ) : (
              items.map((task) => (
                <Panel key={task.id} padding="sm" className="space-y-2">
                  <p className="text-sm font-medium leading-snug">{tr(task.title)}</p>
                  <div className="flex items-center justify-between text-xs text-muted-foreground">
                    <span className="inline-flex items-center gap-1">
                      <User className="size-3" aria-hidden />
                      {task.assignee}
                    </span>
                    <Badge
                      variant="outline"
                      className={cn(
                        "text-[10px]",
                        task.priority === "high" && "border-error/30 text-error",
                        task.priority === "medium" && "border-warning/30 text-warning",
                      )}
                    >
                      {tr(task.priority)}
                    </Badge>
                  </div>
                </Panel>
              ))
            )}
          </div>
        );
      })}
    </div>
  );
}

export function RiskCard({
  risk,
}: {
  risk: { id: string; title: string; severity: "low" | "medium" | "high"; owner: string };
}) {
  const tr = useTr();
  return (
    <Panel padding="sm" className="flex items-center gap-3">
      <AlertOctagon
        className={cn(
          "size-4 shrink-0",
          risk.severity === "high" && "text-error",
          risk.severity === "medium" && "text-warning",
          risk.severity === "low" && "text-muted-foreground",
        )}
        aria-hidden
      />
      <div className="flex-1">
        <p className="text-sm font-medium">{tr(risk.title)}</p>
        <p className="text-xs text-muted-foreground">{tr("Owner")}{": "}{risk.owner}</p>
      </div>
      <Badge variant="outline" className="capitalize">
        {tr(risk.severity)}
      </Badge>
    </Panel>
  );
}

export function ActivityLog({ items }: { items: ActivityItem[] }) {
  const { formatDate } = useI18n();
  return (
    <ol className="space-y-4">
      {items.map((item) => (
        <li key={item.id} className="flex gap-3">
          <span
            className={cn(
              "mt-1 size-2 shrink-0 rounded-full",
              item.kind === "ai" && "bg-primary",
              item.kind === "human" && "bg-sage",
              item.kind === "system" && "bg-muted-foreground",
            )}
            aria-hidden
          />
          <div className="space-y-0.5">
            <p className="text-sm">
              <span className="font-medium">{item.actor}</span> {item.action}{" "}
              <span className="font-medium">{item.target}</span>
            </p>
            <p className="text-xs text-muted-foreground">{formatDate(item.at)}</p>
          </div>
        </li>
      ))}
    </ol>
  );
}

export function ContractSummary({ contract }: { contract: Contract }) {
  const { tr, formatDate } = useI18n();
  return (
    <Panel className="space-y-3">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="font-medium">{contract.title}</p>
          <p className="text-xs text-muted-foreground">{contract.parties.join(" · ")}</p>
        </div>
        <Badge variant="secondary" className="capitalize">
          {tr(contract.status)}
        </Badge>
      </div>
      <ul className="space-y-1.5 text-sm text-muted-foreground">
        {contract.terms.map((term) => (
          <li key={term} className="flex gap-2">
            <CheckCircle2 className="mt-0.5 size-3.5 shrink-0 text-success" aria-hidden />
            {term}
          </li>
        ))}
      </ul>
      <div className="flex items-center justify-between border-t border-border pt-3">
        <PriceDisplay price={contract.value} />
        <span className="inline-flex items-center gap-1 text-xs text-muted-foreground">
          <CalendarDays className="size-3.5" aria-hidden />
          {contract.signedAt ? formatDate(contract.signedAt) : tr("Unsigned")}
        </span>
      </div>
      <Button variant="outline" size="sm" className="w-full">
        {tr("Open contract")}
      </Button>
    </Panel>
  );
}
