import { MoneyAmount } from "@/design-system/money-amount";
import { createFileRoute, Link } from "@tanstack/react-router";
import { TrendingDown, TrendingUp } from "lucide-react";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, EmptyState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Panel } from "@/design-system/primitives";
import {
  AIPanel,
  Bullets,
  FreelancerShell,
  MetricBar,
  money,
  Section,
} from "@/features/freelancer/kit";
import { useGrowthPlan } from "@/hooks/use-freelancer";

export const Route = createFileRoute("/freelancer/growth")({
  head: () =>
    meta(
      "Growth — USAM freelancer",
      "Where you stand, what the market wants, and the fastest path to higher income.",
    ),
  component: GrowthPage,
});

function GrowthPage() {
  const growth = useGrowthPlan();

  return (
    <FreelancerShell
      title="Growth"
      description="A view of your position and the moves that pay best next."
      actions={
        <Button asChild size="sm" variant="outline">
          <Link to="/freelancer/learning">Build learning plan</Link>
        </Button>
      }
    >
      <AsyncState query={growth} skeleton={<GridSkeleton count={3} />}>
        {(data) =>
          data.skillGaps.length +
            data.marketDemand.length +
            data.recommendedSkills.length +
            data.recommendedServices.length +
            data.recommendedIndustries.length +
            data.incomeOpportunities.length ===
          0 ? (
            <EmptyState
              title="No growth data yet"
              body="Growth advice needs market data and your delivered work. Neither is connected yet, so nothing is shown instead of made-up numbers."
            />
          ) : (
            <div className="space-y-8">
              {data.position.rank && data.position.percentile !== null ? (
                <Panel className="space-y-3">
                  <p className="text-xs uppercase tracking-[0.08em] text-muted-foreground">
                    Current position
                  </p>
                  <p className="text-2xl font-semibold">{data.position.rank}</p>
                  <p className="text-sm text-muted-foreground">{data.position.category}</p>
                  <MetricBar label="Percentile in category" value={data.position.percentile} />
                </Panel>
              ) : null}

              <Section title="Skill gaps" description="What is holding back higher-value work.">
                <div className="grid gap-3 md:grid-cols-2">
                  {data.skillGaps.map((gap) => (
                    <Panel key={gap.skill} className="space-y-2">
                      <div className="flex items-center justify-between">
                        <h3 className="text-sm font-semibold">{gap.skill}</h3>
                        <Badge variant="outline">demand {gap.demand}</Badge>
                      </div>
                      <p className="text-sm text-muted-foreground">{gap.gap}</p>
                    </Panel>
                  ))}
                </div>
              </Section>

              <Section title="Market demand">
                <Panel>
                  <ul className="divide-y divide-border">
                    {data.marketDemand.map((item) => (
                      <li
                        key={item.area}
                        className="flex items-center justify-between gap-3 py-3 text-sm"
                      >
                        <span className="font-medium">{item.area}</span>
                        <span className="flex items-center gap-2 text-muted-foreground">
                          index {item.index}
                          {item.trend === "down" ? (
                            <TrendingDown className="size-4 text-error" aria-label="falling" />
                          ) : (
                            <TrendingUp className="size-4 text-success" aria-label="rising" />
                          )}
                        </span>
                      </li>
                    ))}
                  </ul>
                </Panel>
              </Section>

              <div className="grid gap-4 md:grid-cols-3">
                <Panel className="space-y-2">
                  <h3 className="text-sm font-semibold">Recommended skills</h3>
                  <Bullets items={data.recommendedSkills} />
                </Panel>
                <Panel className="space-y-2">
                  <h3 className="text-sm font-semibold">Recommended services</h3>
                  <Bullets items={data.recommendedServices} />
                </Panel>
                <Panel className="space-y-2">
                  <h3 className="text-sm font-semibold">Recommended industries</h3>
                  <Bullets items={data.recommendedIndustries} />
                </Panel>
              </div>

              <AIPanel title="Income opportunities">
                <ul className="space-y-2 text-sm">
                  {data.incomeOpportunities.map((item) => (
                    <li
                      key={item.title}
                      className="flex flex-wrap items-center justify-between gap-2"
                    >
                      <span className="font-medium">{item.title}</span>
                      <span className="text-muted-foreground">
                        <MoneyAmount amount={item.potential} currency={"USD"} maximumFractionDigits={0} /> · {item.effort} effort
                      </span>
                    </li>
                  ))}
                </ul>
              </AIPanel>
            </div>
          )
        }
      </AsyncState>
    </FreelancerShell>
  );
}
