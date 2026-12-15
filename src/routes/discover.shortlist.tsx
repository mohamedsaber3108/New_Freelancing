import { MoneyAmount } from "@/design-system/money-amount";
import { Link, createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { EmptyState } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import { Panel, Text } from "@/design-system/primitives";
import { JourneyPage, money } from "@/features/engagement/journey-kit";
import { MatchCandidateCard } from "@/features/engagement/matching";
import { journeyStep, useEngagementStore } from "@/stores/engagement-store";

export const Route = createFileRoute("/discover/shortlist")({
  head: () =>
    meta(
      "Shortlist — compare, interview and invite candidates",
      "Compare shortlisted providers side by side on score, price, availability and risk, then interview or request a proposal.",
    ),
  component: ShortlistPage,
});

function ShortlistPage() {
  const state = useEngagementStore();
  const { shortlist, interviews, selectCandidate } = state;

  return (
    <JourneyPage
      step={Math.max(5, journeyStep(state))}
      eyebrow="Shortlist"
      title="Your candidates"
      description="Saved candidates, side by side. Interview them, capture evidence, then invite the strongest to propose."
    >
      {shortlist.length ? (
        <div className="space-y-6">
          <Panel padding="none" className="overflow-x-auto">
            <table className="w-full min-w-[720px] text-sm">
              <caption className="sr-only">Shortlist comparison</caption>
              <thead className="bg-muted/40 text-start">
                <tr>
                  {["Candidate", "Score", "Indicative price", "Starts in", "Risk", "Interview", ""].map(
                    (heading) => (
                      <th key={heading} scope="col" className="p-3 text-start font-medium">
                        {heading}
                      </th>
                    ),
                  )}
                </tr>
              </thead>
              <tbody>
                {shortlist.map((candidate) => (
                  <tr key={candidate.id} className="border-t border-border">
                    <td className="p-3 font-medium">{candidate.name}</td>
                    <td className="p-3">{candidate.score}%</td>
                    <td className="p-3"><MoneyAmount amount={candidate.indicativePrice} currency={candidate.currency} maximumFractionDigits={0} /></td>
                    <td className="p-3">{candidate.startWithinDays} days</td>
                    <td className="p-3 capitalize">{candidate.risk.level}</td>
                    <td className="p-3 capitalize">
                      {interviews[candidate.id]?.decision ?? "Not started"}
                    </td>
                    <td className="p-3">
                      <div className="flex flex-wrap gap-2">
                        <Button size="sm" variant="outline" asChild>
                          <Link
                            to="/discover/interview/$candidateId"
                            params={{ candidateId: candidate.id }}
                          >
                            Interview
                          </Link>
                        </Button>
                        <Button size="sm" asChild onClick={() => selectCandidate(candidate.id)}>
                          <Link to="/discover/proposal">Request proposal</Link>
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Panel>

          <div className="space-y-4">
            <Text token="label">Full detail</Text>
            {shortlist.map((candidate) => (
              <MatchCandidateCard key={candidate.id} candidate={candidate} />
            ))}
          </div>
        </div>
      ) : (
        <EmptyState
          title="Nothing shortlisted yet"
          body="Save candidates from your matches to compare and interview them here."
          action={
            <Button asChild>
              <Link to="/discover/matches">See matches</Link>
            </Button>
          }
        />
      )}
    </JourneyPage>
  );
}
