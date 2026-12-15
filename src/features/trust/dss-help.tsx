/**
 * Help centre: how the Delivery Success Score (DSS) and levels are worked out (Spec 09 task 2).
 * The formula, weights and thresholds are read from GET /trust/help/dss, which prints the values
 * the server computes with (apps/trust/dss.py and levels.py), so this page cannot drift from the
 * code. The explanations around them are fixed text in English and Arabic.
 */
import { useQuery } from "@tanstack/react-query";

import { AsyncState, CardSkeleton, EmptyState } from "@/components/states/state-views";
import { Panel } from "@/design-system/primitives";
import { useI18n } from "@/i18n/provider";
import { AppShell } from "@/layouts/app-shell";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import { trustService } from "@/services/trust";

const COMPONENT_LABEL: Record<string, string> = {
  first_pass_acceptance: "First-pass acceptance: milestones accepted without a request for changes",
  on_time: "On-time delivery: milestones handed in on or before their due date",
  dispute_free: "1 minus the weighted dispute rate (a dispute the client won counts most)",
  rehire_rate: "Rehire rate: share of clients who hired you more than once",
  review_criteria: "Review criteria: average of the five review scores, from public reviews",
};

export function DssHelpPage() {
  const { tr, formatNumber } = useI18n();
  const query = useQuery({
    queryKey: ["trust", "dss-formula"],
    queryFn: trustService.dssFormula,
    enabled: !IS_MOCK_TRANSPORT,
  });
  return (
    <AppShell
      title={tr("How the Delivery Success Score works")}
      description={tr("The exact formula USAM uses. There is no hidden scoring.")}
    >
      <div className="space-y-6">
        <Panel className="space-y-2">
          <p>
            {tr(
              "The Delivery Success Score (DSS) goes from 0 to 100. It is worked out every night from your completed contracts in the last 24 months.",
            )}
          </p>
          <p>
            {tr(
              "A provider with few contracts is pulled toward the platform average, so one good or bad contract does not decide the score. When a part has no data yet, the platform average is used for that part.",
            )}
          </p>
          <p>
            {tr(
              "Your score is shown only after 3 completed contracts. Before that your profile says New talent.",
            )}
          </p>
          <p>{tr("Private feedback is read by the USAM team. It is not part of the score.")}</p>
        </Panel>
        {IS_MOCK_TRANSPORT ? (
          <EmptyState title={tr("The formula is loaded from the live service")} body={tr("This page has no demo data.")} />
        ) : (
          <AsyncState query={query} skeleton={<CardSkeleton rows={4} />}>
            {(f) => (
              <>
                <Panel className="space-y-3">
                  <h2 className="font-semibold">{tr("The formula")}</h2>
                  <pre dir="ltr" className="overflow-x-auto whitespace-pre-wrap rounded-md bg-muted p-3 text-sm">
                    {f.formula}
                  </pre>
                  <ul className="space-y-1 text-sm">
                    {Object.entries(f.weights).map(([key, weight]) => (
                      <li key={key}>
                        <bdi dir="ltr">{weight}</bdi> · {tr(COMPONENT_LABEL[key] ?? key)}
                      </li>
                    ))}
                  </ul>
                  <p className="text-sm text-muted-foreground">
                    {tr("k (smoothing strength)")}: <bdi>{formatNumber(f.k)}</bdi> ·{" "}
                    {tr("Minimum contracts to show a score")}: <bdi>{formatNumber(f.minContracts)}</bdi> ·{" "}
                    {tr("Formula version")}: <bdi dir="ltr">{f.version}</bdi>
                  </p>
                </Panel>
                <Panel className="space-y-3">
                  <h2 className="font-semibold">{tr("Levels")}</h2>
                  <p className="text-sm text-muted-foreground">
                    {tr("Levels are checked once a month. Top and Established also need no confirmed policy violation in the last 6 months.")}
                  </p>
                  <ul className="space-y-1 text-sm">
                    {f.levels.map((l) => (
                      <li key={l.level}>
                        <span className="font-medium">{tr(l.level)}</span>
                        {l.minDss ? (
                          <>
                            {" "}
                            · {tr("DSS at least")} <bdi>{l.minDss}</bdi> · {tr("completed contracts at least")}{" "}
                            <bdi>{formatNumber(l.minContracts)}</bdi> · {tr("earnings at least")}{" "}
                            <bdi>{l.minEarnings}</bdi>
                          </>
                        ) : (
                          <> · {tr("Everyone starts here")}</>
                        )}
                      </li>
                    ))}
                  </ul>
                </Panel>
              </>
            )}
          </AsyncState>
        )}
      </div>
    </AppShell>
  );
}
