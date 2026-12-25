import { createFileRoute } from "@tanstack/react-router";
import { CheckCircle2, TriangleAlert } from "lucide-react";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Panel } from "@/design-system/primitives";
import { FreelancerShell, KeyValue, MetricBar, Section } from "@/features/freelancer/kit";
import { useReputation } from "@/hooks/use-freelancer";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/freelancer/reputation")({
  head: () =>
    meta(
      "Reputation — USAM freelancer",
      "Quality, reliability, communication, on-time delivery, outcomes and verification level.",
    ),
  component: ReputationPage,
});

function ReputationPage() {
  const tr = useTr();
  const reputation = useReputation();

  return (
    <FreelancerShell title={tr("Reputation")} description={tr("Earned from delivered outcomes, not from star-rating averages.")}>
      <AsyncState query={reputation} skeleton={<GridSkeleton count={3} />}>
        {(data) => {
          const maxScore = Math.max(...data.history.map((h) => h.score), 100);
          return (
            <div className="space-y-8">
              <div className="grid gap-4 md:grid-cols-3">
                <Panel className="space-y-1">
                  <p className="text-xs uppercase tracking-[0.08em] text-muted-foreground">{tr("Overall")}</p>
                  <p className="text-3xl font-semibold">{data.score}</p>
                  <Badge variant="outline">{tr(data.level)}</Badge>
                </Panel>
                <Panel className="space-y-1">
                  <p className="text-xs uppercase tracking-[0.08em] text-muted-foreground">{tr("Complexity adjusted")}</p>
                  <p className="text-3xl font-semibold">{data.complexityAdjusted}</p>
                  <p className="text-sm text-muted-foreground">{tr("Weighted for how hard the work was.")}</p>
                </Panel>
                <Panel className="space-y-1">
                  <p className="text-xs uppercase tracking-[0.08em] text-muted-foreground">{tr("Client satisfaction")}</p>
                  <p className="text-3xl font-semibold">{data.clientSatisfaction}%</p>
                  <p className="text-sm text-muted-foreground">{tr("Verification")}{": "}{data.verification}</p>
                </Panel>
              </div>

              <Section title={tr("Breakdown")}>
                <Panel className="space-y-3">
                  {data.breakdown.map((item) => (
                    <MetricBar key={item.label} label={tr(item.label)} value={item.value} />
                  ))}
                </Panel>
              </Section>

              <Section title={tr("Trend")}>
                <Panel>
                  <div className="flex h-40 items-end gap-3">
                    {data.history.map((point) => (
                      <div key={point.month} className="flex flex-1 flex-col items-center gap-2">
                        <div
                          className="w-full rounded-t bg-primary/70"
                          style={{ height: `${(point.score / maxScore) * 100}%` }}
                          role="img"
                          aria-label={`${point.month}: ${point.score}`}
                        />
                        <span className="text-xs text-muted-foreground">{point.month}</span>
                      </div>
                    ))}
                  </div>
                </Panel>
              </Section>

              <Section title={tr("Signals")}>
                <div className="grid gap-3 md:grid-cols-2">
                  {data.signals.map((signal) => (
                    <Panel key={signal.label} className="flex gap-3">
                      {signal.tone === "positive" ? (
                        <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-success" aria-hidden />
                      ) : (
                        <TriangleAlert className="mt-0.5 size-4 shrink-0 text-warning" aria-hidden />
                      )}
                      <div>
                        <p className="text-sm font-medium">{tr(signal.label)}</p>
                        <p className="text-sm text-muted-foreground">{signal.detail}</p>
                      </div>
                    </Panel>
                  ))}
                </div>
              </Section>

              <Section
                title={tr("Client feedback")}
                description={tr("What clients wrote after each engagement closed, with the outcome it produced.")}
              >
                <div className="space-y-3">
                  {data.reviews.map((review) => (
                    <Panel key={review.id} className="space-y-2">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div>
                          <p className="text-sm font-medium">{review.client}</p>
                          <p className="text-xs text-muted-foreground">
                            {review.project} · {review.at}
                          </p>
                        </div>
                        <div className="flex items-center gap-2">
                          <Badge variant="secondary">{review.outcome}</Badge>
                          <span
                            className="text-sm font-medium"
                            aria-label={`${tr("Rated")} ${review.rating} ${tr("out of")} 5`}
                          >
                            {review.rating.toFixed(1)} / 5
                          </span>
                        </div>
                      </div>
                      <p className="text-sm text-muted-foreground">{tr(review.body)}</p>
                      {review.reply ? (
                        <p className="border-s-2 border-border ps-3 text-sm text-muted-foreground">
                          <span className="font-medium text-foreground">{tr("Your reply")}{": "}</span>
                          {review.reply}
                        </p>
                      ) : null}
                    </Panel>
                  ))}
                </div>
              </Section>

              <KeyValue
                items={[
                  { label: tr("Verification level"), value: data.verification },
                  { label: tr("Reputation level"), value: data.level },
                ]}
              />
            </div>
          );
        }}
      </AsyncState>
    </FreelancerShell>
  );
}
