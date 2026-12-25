import { createFileRoute } from "@tanstack/react-router";
import { CalendarClock } from "lucide-react";

import { Section } from "@/components/marketing/page-kit";
import {
  CATALOG_STALE_MS,
  catalogHead,
  catalogLoader,
  langDeps,
  validateLangSearch,
} from "@/components/seo/catalog-head";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import {
  AvailabilityIndicator,
  Panel,
  PriceDisplay,
  Rating,
  StatCard,
  VerificationBadge,
} from "@/design-system/primitives";
import {
  AskAiButton,
  ContactActions,
  DetailSection,
  MetaRow,
  ReviewList,
  SectionNav,
  SimilarRail,
} from "@/features/offering/offering-kit";
import { useTeamProfile } from "@/hooks/use-platform-data";
import { PublicShell } from "@/layouts/public-shell";
import { useTr } from "@/i18n/provider";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/teams/$teamId")({
  validateSearch: validateLangSearch,
  loaderDeps: langDeps,
  loader: catalogLoader<{ teamId: string }>("team", (p) => p.teamId),
  staleTime: CATALOG_STALE_MS,
  head: ({ loaderData }) =>
    catalogHead(loaderData, {
      title: headText("Team — members, capacity, track record and pricing"),
      description: "See who is on the squad, what they have shipped, how much capacity is open and what an engagement costs.",
    }),
  component: TeamDetailPage,
});

const nav = [
  { id: "about", label: "About" },
  { id: "members", label: "Members" },
  { id: "skills", label: "Skills" },
  { id: "projects", label: "Past projects" },
  { id: "capacity", label: "Capacity" },
  { id: "pricing", label: "Pricing" },
  { id: "performance", label: "Performance" },
  { id: "reviews", label: "Reviews" },
  { id: "related", label: "Related teams" },
];

function TeamDetailPage() {
  const tr = useTr();
  const { teamId } = Route.useParams();
  const query = useTeamProfile(teamId);

  return (
    <PublicShell>
      <AsyncState query={query} skeleton={<Section><GridSkeleton count={3} /></Section>}>
        {(team) => (
          <>
            <Section className="pb-6">
              <div className="space-y-5">
                <div className="flex flex-wrap items-center gap-3">
                  <VerificationBadge level={team.verification} />
                  <AvailabilityIndicator status={team.availability} />
                  <Rating value={team.rating} count={team.reviewCount} />
                </div>
                <h1 className="text-3xl font-semibold tracking-[-0.03em] sm:text-4xl">{team.name}</h1>
                <p className="max-w-2xl text-muted-foreground">{team.focus}</p>
                <div className="flex flex-wrap gap-2">
                  <Button size="lg">{tr("Engage this team")}</Button>
                  <ContactActions label={tr("Message the team lead")} />
                  <AskAiButton
                    subject={team.name}
                    context={[
                      "Does this squad cover every role my project needs?",
                      "How does a team compare with hiring individuals for this work?",
                      "What happens if their capacity shifts mid-project?",
                    ]}
                  />
                </div>
              </div>
            </Section>

            <SectionNav items={nav} />

            <DetailSection id="about" title={tr("About the team")}>
              <Panel padding="lg" className="space-y-5">
                <p className="text-sm text-muted-foreground">{team.about}</p>
                <MetaRow
                  items={[
                    { label: "Members", value: team.members.length },
                    { label: "Industries", value: team.industries.join(", ") },
                    { label: "Rating", value: team.rating.toFixed(1) },
                    { label: "Reviews", value: team.reviewCount },
                  ]}
                />
              </Panel>
            </DetailSection>

            <DetailSection id="members" title={tr("Who you get")} muted>
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                {team.members.map((member) => (
                  <Panel key={member.id} className="space-y-3">
                    <div className="flex items-center gap-3">
                      <Avatar>
                        <AvatarFallback>{member.initials}</AvatarFallback>
                      </Avatar>
                      <div>
                        <p className="font-medium">{member.name}</p>
                        <p className="text-xs text-muted-foreground">
                          {member.role} · {member.years}{" "}{tr("yrs")}
                        </p>
                      </div>
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {member.skills.map((skill) => (
                        <Badge key={skill} variant="secondary" className="text-[11px]">
                          {tr(skill)}
                        </Badge>
                      ))}
                    </div>
                  </Panel>
                ))}
              </div>
            </DetailSection>

            <DetailSection id="skills" title={tr("Combined capability")}>
              <div className="flex flex-wrap gap-2">
                {team.skills.map((skill) => (
                  <Badge key={skill} variant="outline">
                    {tr(skill)}
                  </Badge>
                ))}
              </div>
            </DetailSection>

            <DetailSection id="projects" title={tr("Past projects")} muted>
              <div className="grid gap-4 md:grid-cols-2">
                {team.pastProjects.map((project) => (
                  <Panel key={project.id} className="space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="font-medium">{project.title}</p>
                      <Badge variant="secondary" className="text-[11px]">
                        {project.duration}
                      </Badge>
                    </div>
                    <p className="text-xs text-muted-foreground">{tr(project.industry)}</p>
                    <p className="text-sm text-success">{project.outcome}</p>
                  </Panel>
                ))}
              </div>
            </DetailSection>

            <DetailSection id="capacity" title={tr("Capacity")}>
              <Panel padding="lg" className="max-w-xl space-y-4">
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">{tr("Open capacity")}</span>
                    <span className="font-medium">{team.capacity.availablePct}%</span>
                  </div>
                  <Progress value={team.capacity.availablePct} />
                </div>
                <p className="text-sm text-muted-foreground">
                  {team.capacity.hoursPerWeek}{" "}{tr("hours per week available.")}
                </p>
                <p className="inline-flex items-center gap-2 text-sm">
                  <CalendarClock className="size-4 text-primary" aria-hidden />
                  {tr("Next opening")}{": "}{team.capacity.nextOpening}
                </p>
              </Panel>
            </DetailSection>

            <DetailSection id="pricing" title={tr("Engagement pricing")} muted>
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                <Panel className="space-y-2">
                  <p className="text-xs uppercase tracking-wide text-muted-foreground">{tr("Monthly retainer")}</p>
                  <PriceDisplay price={team.pricing.monthly} suffix="/month" />
                </Panel>
                <Panel className="space-y-2">
                  <p className="text-xs uppercase tracking-wide text-muted-foreground">{tr("Two-week sprint")}</p>
                  <PriceDisplay price={team.pricing.sprint} suffix="/sprint" />
                </Panel>
                <Panel className="space-y-2">
                  <p className="text-xs uppercase tracking-wide text-muted-foreground">{tr("Note")}</p>
                  <p className="text-sm text-muted-foreground">{team.pricing.note}</p>
                </Panel>
              </div>
            </DetailSection>

            <DetailSection id="performance" title={tr("Performance")}>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                {team.performance.map((entry) => (
                  <StatCard key={entry.label} label={tr(entry.label)} value={entry.value} />
                ))}
              </div>
            </DetailSection>

            <DetailSection id="reviews" title={tr("Reviews")} muted>
              <ReviewList reviews={team.reviews} />
            </DetailSection>

            <DetailSection id="related" title={tr("Similar teams")}>
              <SimilarRail title={tr("Team")} items={team.related} />
            </DetailSection>
          </>
        )}
      </AsyncState>
    </PublicShell>
  );
}
