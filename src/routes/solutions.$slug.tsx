import { createFileRoute, Link } from "@tanstack/react-router";
import { AlertTriangle, Target } from "lucide-react";

import { Section } from "@/components/marketing/page-kit";
import {
  CATALOG_STALE_MS,
  catalogHead,
  catalogLoader,
  langDeps,
  validateLangSearch,
} from "@/components/seo/catalog-head";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Panel, PriceDisplay, StatCard } from "@/design-system/primitives";
import { EstimatePanel } from "@/features/buying/estimate-panel";
import {
  AskAiButton,
  ContactActions,
  DetailSection,
  List,
  MetaRow,
  SectionNav,
  SimilarRail,
} from "@/features/offering/offering-kit";
import { SolutionConfigurator } from "@/features/offering/solution-configurator";
import { useSolutionOffering } from "@/hooks/use-platform-data";
import { PublicShell } from "@/layouts/public-shell";
import { cn } from "@/lib/utils";
import { useTr } from "@/i18n/provider";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/solutions/$slug")({
  validateSearch: validateLangSearch,
  loaderDeps: langDeps,
  loader: catalogLoader<{ slug: string }>("solution", (p) => p.slug),
  staleTime: CATALOG_STALE_MS,
  head: ({ loaderData }) =>
    catalogHead(loaderData, {
      title: headText("Solution — scope, plan, price and accepted outcome"),
      description: "A packaged solution with milestones, team shape, pricing bands, assumptions, risks and acceptance criteria.",
    }),
  component: SolutionDetailPage,
});

const nav = [
  { id: "recommendation", label: "Recommendation" },
  { id: "configure", label: "Configure" },
  { id: "plan", label: "Plan" },
  { id: "team", label: "Team" },
  { id: "pricing", label: "Pricing" },
  { id: "acceptance", label: "Acceptance" },
  { id: "risks", label: "Risks" },
  { id: "related", label: "Related" },
];

function SolutionDetailPage() {
  const tr = useTr();
  const { slug } = Route.useParams();
  const query = useSolutionOffering(slug);

  return (
    <PublicShell>
      <AsyncState query={query} skeleton={<Section><GridSkeleton count={3} /></Section>}>
        {(solution) => (
          <>
            <Section className="pb-6">
              <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_20rem]">
                <div className="space-y-5">
                  <Badge variant="secondary">{tr("Managed solution")}</Badge>
                  <h1 className="text-3xl font-semibold tracking-[-0.03em] sm:text-4xl">
                    {tr(solution.title)}
                  </h1>
                  <div className="grid gap-4 sm:grid-cols-2">
                    <Panel className="space-y-1.5">
                      <p className="text-xs uppercase tracking-wide text-muted-foreground">{tr("The problem")}</p>
                      <p className="text-sm">{solution.problem}</p>
                    </Panel>
                    <Panel className="space-y-1.5">
                      <p className="text-xs uppercase tracking-wide text-muted-foreground">{tr("The outcome")}</p>
                      <p className="text-sm">{solution.desiredOutcome}</p>
                    </Panel>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Button asChild size="lg">
                      <a href="#configure">{tr("Configure this solution")}</a>
                    </Button>
                    <ContactActions label={tr("Talk to the solution lead")} />
                    <AskAiButton
                      subject={solution.title}
                      context={[
                        "Is a managed solution the right path for my problem?",
                        "What would change if I cut the timeline in half?",
                        "Which assumptions here are most likely to break?",
                      ]}
                    />
                  </div>
                </div>

                <Panel padding="lg" className="h-fit space-y-4">
                  <p className="text-xs uppercase tracking-wide text-muted-foreground">{tr("Indicative price")}</p>
                  <PriceDisplay price={solution.pricing.base} suffix={solution.pricing.model} />
                  <EstimatePanel solutionId={solution.id} />
                  <p className="text-sm text-muted-foreground">
                    {tr("Typical range $")}{solution.pricing.band.low.amount.toLocaleString()} – $
                    {solution.pricing.band.high.amount.toLocaleString()}
                  </p>
                  <MetaRow
                    items={[
                      { label: "Timeline", value: `${solution.timelineWeeks} weeks` },
                      {
                        label: "Team",
                        value: `${solution.roles.reduce((sum, role) => sum + role.count, 0)} people`,
                      },
                    ]}
                  />
                </Panel>
              </div>
            </Section>

            <SectionNav items={nav} />

            <DetailSection
              id="recommendation"
              title={tr("Why this is recommended")}
              description={tr("Written against the problem, not against a template.")}
            >
              <Panel padding="lg" className="space-y-6">
                <p className="text-sm">{solution.recommendation}</p>
                <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                  {solution.expectedOutcome.map((outcome) => (
                    <StatCard key={outcome.label} label={tr(outcome.label)} value={outcome.value} />
                  ))}
                </div>
                <div className="grid gap-6 md:grid-cols-2">
                  <List label={tr("Assumptions")} items={solution.assumptions} />
                  <List label={tr("Dependencies on you")} items={solution.dependencies} />
                </div>
              </Panel>
            </DetailSection>

            <DetailSection
              id="configure"
              title={tr("Configure the solution")}
              description={tr("Change scope, team size, priority and included services — cost, timeline and risk respond.")}
              muted
            >
              <SolutionConfigurator solution={solution} />
            </DetailSection>

            <DetailSection id="plan" title={tr("Milestones")}>
              <ol className="space-y-4">
                {solution.milestones.map((milestone, index) => (
                  <li key={milestone.id}>
                    <Panel padding="lg" className="space-y-3">
                      <div className="flex flex-wrap items-center justify-between gap-3">
                        <p className="font-medium">
                          <span className="text-primary">M{index + 1}</span> · {tr(milestone.label)}
                        </p>
                        <Badge variant="outline" className="text-[11px]">
                          {milestone.weeks}{" "}{tr("weeks")}
                        </Badge>
                      </div>
                      <p className="inline-flex gap-2 text-sm text-muted-foreground">
                        <Target className="mt-0.5 size-4 shrink-0 text-primary" aria-hidden />
                        {milestone.outcome}
                      </p>
                      <div className="flex flex-wrap gap-1.5">
                        {milestone.deliverables.map((deliverable) => (
                          <Badge key={deliverable} variant="secondary" className="text-[11px]">
                            {deliverable}
                          </Badge>
                        ))}
                      </div>
                    </Panel>
                  </li>
                ))}
              </ol>
            </DetailSection>

            <DetailSection id="team" title={tr("Who delivers it")} muted>
              <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
                <div className="grid gap-4 sm:grid-cols-2">
                  {solution.roles.map((role) => (
                    <Panel key={role.role} className="space-y-1.5">
                      <p className="font-medium">{tr(role.role)}</p>
                      <p className="text-sm text-muted-foreground">
                        {role.count} × {role.allocationPct}{"% "}{tr("allocation")}
                      </p>
                    </Panel>
                  ))}
                </div>
                <Panel padding="lg" className="h-fit space-y-3">
                  <p className="text-xs uppercase tracking-wide text-muted-foreground">{tr("Lead team")}</p>
                  <p className="font-semibold">{solution.team.name}</p>
                  <p className="text-sm text-muted-foreground">{solution.team.focus}</p>
                  <Button asChild variant="outline" size="sm">
                    <Link to="/teams/$teamId" params={{ teamId: solution.team.teamId }}>
                      {tr("View the team")}
                    </Link>
                  </Button>
                </Panel>
              </div>
              <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {solution.includedServices.map((service) => (
                  <Panel key={service.id} className="flex items-center justify-between gap-3">
                    <Link
                      to="/services/$slug"
                      params={{ slug: service.slug }}
                      className="focus-ring text-sm font-medium hover:underline"
                    >
                      {tr(service.title)}
                    </Link>
                    <PriceDisplay price={service.price} size="sm" />
                  </Panel>
                ))}
              </div>
            </DetailSection>

            <DetailSection id="pricing" title={tr("Pricing model")}>
              <Panel padding="lg" className="space-y-4">
                <p className="text-sm text-muted-foreground">{solution.pricing.model}</p>
                <MetaRow
                  items={[
                    { label: "Base", value: `$${solution.pricing.base.amount.toLocaleString()}` },
                    { label: tr("Low band"), value: `$${solution.pricing.band.low.amount.toLocaleString()}` },
                    { label: tr("High band"), value: `$${solution.pricing.band.high.amount.toLocaleString()}` },
                    { label: "Add-ons", value: solution.addons.length },
                  ]}
                />
              </Panel>
            </DetailSection>

            <DetailSection
              id="acceptance"
              title={tr("Acceptance criteria")}
              description={tr("Payment releases against these, not against effort.")}
              muted
            >
              <Panel padding="lg">
                <List label={tr("Accepted when")} items={solution.acceptanceCriteria} />
              </Panel>
            </DetailSection>

            <DetailSection id="risks" title={tr("Risks and mitigations")}>
              <div className="grid gap-4 md:grid-cols-2">
                {solution.risks.map((risk) => (
                  <Panel key={risk.label} className="space-y-2">
                    <p className="inline-flex items-center gap-2 font-medium">
                      <AlertTriangle
                        className={cn(
                          "size-4",
                          risk.severity === "high"
                            ? "text-error"
                            : risk.severity === "medium"
                              ? "text-warning"
                              : "text-muted-foreground",
                        )}
                        aria-hidden
                      />
                      {tr(risk.label)}
                    </p>
                    <p className="text-sm text-muted-foreground">{risk.mitigation}</p>
                  </Panel>
                ))}
              </div>
            </DetailSection>

            <DetailSection id="related" title={tr("Related solutions")} muted>
              <SimilarRail title={tr("Solution")} items={solution.related} />
            </DetailSection>
          </>
        )}
      </AsyncState>
    </PublicShell>
  );
}
