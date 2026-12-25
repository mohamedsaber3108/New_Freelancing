/** Ranked matching, shortlist and comparison. */
import { Link } from "@tanstack/react-router";
import { BadgeCheck, Bookmark, BookmarkCheck, MessageSquare, ShieldAlert } from "lucide-react";

import { CardSkeleton, EmptyState, ErrorState } from "@/components/states/state-views";
import { MatchScore, Panel, Rating, Text } from "@/design-system/primitives";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useMatches } from "@/hooks/use-platform-data";
import { useEngagementStore } from "@/stores/engagement-store";
import type { MatchCandidate } from "@/types/engagement";

import { Bullets, KeyValue, money } from "./journey-kit";
import { useTr } from "@/i18n/provider";

const budgetCopy: Record<MatchCandidate["budgetFit"], string> = {
  under: "Below your range",
  within: "Inside your range",
  above: "Above your range",
};

export function MatchCandidateCard({
  candidate,
  actions = true,
}: {
  candidate: MatchCandidate;
  actions?: boolean;
}) {
  const tr = useTr();
  const { isShortlisted, toggleShortlist } = useEngagementStore();
  const saved = isShortlisted(candidate.id);

  return (
    <Panel padding="lg" className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex items-start gap-3">
          <span className="grid size-11 place-items-center rounded-full bg-muted text-sm font-semibold">
            {candidate.initials}
          </span>
          <div>
            <Text as="h3" token="h4">
              {candidate.name}
            </Text>
            <Text className="text-sm text-muted-foreground">{candidate.headline}</Text>
            <div className="mt-1 flex flex-wrap items-center gap-3">
              <Rating value={candidate.rating} count={candidate.reviewCount} />
              <Badge variant="secondary" className="capitalize">
                {tr(candidate.kind)}
              </Badge>
            </div>
          </div>
        </div>
        <MatchScore score={candidate.score} />
      </div>

      <div>
        <Text token="label">{tr("Why this match")}</Text>
        <Bullets items={candidate.why} tone="positive" />
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <Text token="label">{tr("Evidence")}</Text>
          <ul className="mt-1 space-y-1.5 text-sm text-muted-foreground">
            {candidate.evidence.map((item) => (
              <li key={item.label} className="flex gap-2">
                <BadgeCheck className="mt-0.5 size-4 shrink-0 text-success" aria-hidden />
                <span>
                  <span className="font-medium text-foreground">{tr(item.label)}:</span> {item.detail}
                </span>
              </li>
            ))}
          </ul>
        </div>
        <div>
          <Text token="label">{tr("Relevant projects")}</Text>
          <ul className="mt-1 space-y-1.5 text-sm text-muted-foreground">
            {candidate.relevantProjects.map((project) => (
              <li key={project.title}>
                {project.title} — {project.outcome} ({project.year})
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="grid gap-4 rounded-lg border border-border bg-muted/30 p-4 sm:grid-cols-2 lg:grid-cols-4">
        <KeyValue
          label={tr("Outcome history")}
          value={`${candidate.outcomeHistory.acceptanceRate}% ${tr("accepted")} · ${candidate.outcomeHistory.onTimePct}% ${tr("on time")}`}
        />
        <KeyValue
          label={tr("Availability")}
          value={`${tr(candidate.availability.replace("_", " "))} · ${tr("starts in")} ${candidate.startWithinDays} ${tr("days")}`}
        />
        <KeyValue
          label={tr("Budget fit")}
          value={`${tr(budgetCopy[candidate.budgetFit])} — ${money(candidate.indicativePrice, candidate.currency)}`}
        />
        <KeyValue
          label={tr("Risk")}
          value={
            <span className="inline-flex items-center gap-1.5">
              <ShieldAlert
                className={
                  candidate.risk.level === "low"
                    ? "size-4 text-success"
                    : candidate.risk.level === "medium"
                      ? "size-4 text-warning"
                      : "size-4 text-error"
                }
                aria-hidden
              />
              <span className="capitalize">{candidate.risk.level}</span>
            </span>
          }
        />
      </div>
      <p className="text-xs text-muted-foreground">{candidate.risk.note}</p>

      {actions ? (
        <div className="flex flex-wrap gap-2">
          <Button variant={saved ? "secondary" : "default"} onClick={() => toggleShortlist(candidate)}>
            {saved ? (
              <>
                <BookmarkCheck className="size-4" aria-hidden />{" "}{tr("Shortlisted")}
              </>
            ) : (
              <>
                <Bookmark className="size-4" aria-hidden />{" "}{tr("Add to shortlist")}
              </>
            )}
          </Button>
          <Button variant="outline" asChild>
            <Link to="/discover/interview/$candidateId" params={{ candidateId: candidate.id }}>
              <MessageSquare className="size-4" aria-hidden />{" "}{tr("Interview")}
            </Link>
          </Button>
          <Button variant="ghost" asChild onClick={() => (saved ? undefined : toggleShortlist(candidate))}>
            <Link to="/discover/proposal">{tr("Get a quote")}</Link>
          </Button>
        </div>
      ) : null}
    </Panel>
  );
}

export function MatchResults() {
  const tr = useTr();
  const { brief, path } = useEngagementStore();
  const query = useMatches(brief, path);

  if (query.isPending) return <CardSkeleton rows={6} />;
  if (query.isError)
    return <ErrorState message="We could not rank providers." onRetry={() => query.refetch()} />;

  const results = query.data?.results ?? [];
  if (!results.length)
    return (
      <EmptyState
        title={tr("No provider clears the bar yet")}
        body={tr("Widen the budget or timeline in your brief and we will re-rank.")}
      />
    );

  return (
    <div className="space-y-4">
      {results.map((candidate) => (
        <MatchCandidateCard key={candidate.id} candidate={candidate} />
      ))}
    </div>
  );
}
