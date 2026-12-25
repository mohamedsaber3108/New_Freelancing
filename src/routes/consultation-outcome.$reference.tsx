import { createFileRoute, Link } from "@tanstack/react-router";
import { ArrowRight, ClipboardList } from "lucide-react";

import { Section, meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Panel } from "@/design-system/primitives";
import { DetailSection, List } from "@/features/offering/offering-kit";
import { useConsultationOutcome } from "@/hooks/use-platform-data";
import { PublicShell } from "@/layouts/public-shell";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/consultation-outcome/$reference")({
  head: () =>
    meta(
      "Consultation outcome and recommended path",
      "Your written diagnosis, next steps and the routes you can take: do it yourself, buy a service, engage a team or hand over a managed outcome.",
    ),
  component: ConsultationOutcomePage,
});

const pathLink: Record<string, { label: string; to: "/talent" | "/services" | "/solutions" | "/teams" | "/experts" | "/how-it-works" }> = {
  self: { label: "See how it works", to: "/how-it-works" },
  expert: { label: "Find another expert", to: "/experts" },
  service: { label: "Browse services", to: "/services" },
  team: { label: "Browse teams", to: "/teams" },
  managed: { label: "Browse solutions", to: "/solutions" },
  continue: { label: "Find talent to continue", to: "/talent" },
};

function ConsultationOutcomePage() {
  const tr = useTr();
  const { reference } = Route.useParams();
  const query = useConsultationOutcome(reference);

  return (
    <PublicShell>
      <AsyncState query={query} skeleton={<Section><GridSkeleton count={3} /></Section>}>
        {(outcome) => (
          <>
            <Section className="pb-6">
              <div className="space-y-4">
                <Badge variant="secondary">
                  <ClipboardList className="size-3.5" aria-hidden />
                  {tr("Reference")}{" "}{outcome.reference}
                </Badge>
                <h1 className="text-3xl font-semibold tracking-[-0.03em] sm:text-4xl">
                  {tr("Your consultation outcome")}
                </h1>
                <p className="max-w-2xl text-muted-foreground">{outcome.summary}</p>
              </div>
            </Section>

            <DetailSection id="notes" title={tr("Session notes")}>
              <Panel padding="lg">
                <List label={tr("What we established")} items={outcome.notes} />
              </Panel>
            </DetailSection>

            <DetailSection id="recommendations" title={tr("Recommendations")} muted>
              <div className="grid gap-4 md:grid-cols-2">
                {outcome.recommendations.map((item) => (
                  <Panel key={item.id} className="space-y-2">
                    <p className="font-medium">{tr(item.label)}</p>
                    <p className="text-sm text-muted-foreground">{tr(item.body)}</p>
                  </Panel>
                ))}
              </div>
            </DetailSection>

            <DetailSection id="next-steps" title={tr("Next steps")}>
              <div className="grid gap-4 md:grid-cols-3">
                {outcome.nextSteps.map((step) => (
                  <Panel key={step.id} className="space-y-1.5">
                    <p className="font-medium">{tr(step.label)}</p>
                    <p className="text-xs text-muted-foreground">
                      {tr(step.owner)}{" · "}{tr("due")}{" "}{step.due}
                    </p>
                  </Panel>
                ))}
              </div>
            </DetailSection>

            <DetailSection
              id="paths"
              title={tr("How you can proceed")}
              description={tr("Same problem, different levels of ownership. Pick the one that matches your capacity.")}
              muted
            >
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                {outcome.proceedOptions.map((option) => {
                  const target = pathLink[option.id] ?? pathLink["expert"]!;
                  return (
                    <Panel key={option.id} className="flex h-full flex-col gap-3">
                      <p className="font-medium">{tr(option.label)}</p>
                      <p className="text-sm text-muted-foreground">{tr(option.body)}</p>
                      <Button asChild variant="outline" size="sm" className="mt-auto">
                        <Link to={target.to}>
                          {tr(option.cta)}
                          <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
                        </Link>
                      </Button>
                    </Panel>
                  );
                })}
              </div>
            </DetailSection>
          </>
        )}
      </AsyncState>
    </PublicShell>
  );
}
