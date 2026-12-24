import { MoneyAmount } from "@/design-system/money-amount";
import { Link, createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { EmptyState } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import { DataTable } from "@/components/ui/data-table";
import { Text } from "@/design-system/primitives";
import { JourneyPage, money } from "@/features/engagement/journey-kit";
import { MatchCandidateCard } from "@/features/engagement/matching";
import { journeyStep, useEngagementStore } from "@/stores/engagement-store";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/discover/shortlist")({
  head: () =>
    meta(
      "Shortlist — compare, interview and invite candidates",
      "Compare shortlisted providers side by side on score, price, availability and risk, then interview or request a proposal.",
    ),
  component: ShortlistPage,
});

function ShortlistPage() {
  const tr = useTr();
  const state = useEngagementStore();
  const { shortlist, interviews, selectCandidate } = state;

  return (
    <JourneyPage
      step={Math.max(5, journeyStep(state))}
      eyebrow={tr("Shortlist")}
      title={tr("Your candidates")}
      description={tr("Saved candidates, side by side. Interview them, capture evidence, then invite the strongest to propose.")}
    >
      {shortlist.length ? (
        <div className="space-y-6">
          <DataTable
            rows={shortlist}
            rowId={(candidate) => candidate.id}
            caption={tr("Shortlist comparison")}
            columns={[
              { id: "name", header: "Candidate", value: (c) => c.name, cell: (c) => <span className="font-medium">{c.name}</span> },
              { id: "score", header: "Score", value: (c) => c.score, cell: (c) => `${c.score}%` },
              {
                id: "price",
                header: "Indicative price",
                value: (c) => c.indicativePrice,
                cell: (c) => <MoneyAmount amount={c.indicativePrice} currency={c.currency} maximumFractionDigits={0} />,
              },
              { id: "start", header: "Starts in", value: (c) => c.startWithinDays, cell: (c) => `${c.startWithinDays} days` },
              { id: "risk", header: "Risk", value: (c) => c.risk.level, cell: (c) => <span className="capitalize">{c.risk.level}</span> },
              {
                id: "interview",
                header: "Interview",
                cell: (c) => <span className="capitalize">{interviews[c.id]?.decision ?? tr("Not started")}</span>,
              },
              {
                id: "actions",
                header: "Actions",
                cell: (c) => (
                  <div className="flex flex-wrap gap-2">
                    <Button size="sm" variant="outline" asChild>
                      <Link to="/discover/interview/$candidateId" params={{ candidateId: c.id }}>
                        {tr("Interview")}
                      </Link>
                    </Button>
                    <Button size="sm" asChild onClick={() => selectCandidate(c.id)}>
                      <Link to="/discover/proposal">{tr("Request proposal")}</Link>
                    </Button>
                  </div>
                ),
              },
            ]}
          />

          <div className="space-y-4">
            <Text token="label">{tr("Full detail")}</Text>
            {shortlist.map((candidate) => (
              <MatchCandidateCard key={candidate.id} candidate={candidate} />
            ))}
          </div>
        </div>
      ) : (
        <EmptyState
          title={tr("Nothing shortlisted yet")}
          body={tr("Save candidates from your matches to compare and interview them here.")}
          action={
            <Button asChild>
              <Link to="/discover/matches">{tr("See matches")}</Link>
            </Button>
          }
        />
      )}
    </JourneyPage>
  );
}
