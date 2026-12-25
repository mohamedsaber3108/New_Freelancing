import { createFileRoute } from "@tanstack/react-router";
import { Bookmark, CalendarClock, Clock, Globe, MapPin, Send, UserPlus } from "lucide-react";

import { Container, Section } from "@/components/marketing/page-kit";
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
  CapacityIndicator,
  Panel,
  PriceDisplay,
  ProviderBadge,
  Rating,
  StatCard,
  VerificationBadge,
} from "@/design-system/primitives";
import {
  AskAiButton,
  CaseStudyCard,
  ContactActions,
  DetailSection,
  MetaRow,
  ReviewList,
  SectionNav,
  SimilarRail,
} from "@/features/offering/offering-kit";
import { useTalentProfile } from "@/hooks/use-platform-data";
import { PublicShell } from "@/layouts/public-shell";
import { useTr } from "@/i18n/provider";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/talent/$username")({
  validateSearch: validateLangSearch,
  loaderDeps: langDeps,
  loader: catalogLoader<{ username: string }>("talent", (p) => p.username),
  staleTime: CATALOG_STALE_MS,
  head: ({ loaderData }) =>
    catalogHead(loaderData, {
      title: headText("Talent profile — evidence, outcomes and availability"),
      description: "See verified skills, proof of work, outcomes, work history, rates and availability before you hire.",
    }),
  component: TalentProfilePage,
});

const nav = [
  { id: "about", label: "About" },
  { id: "skills", label: "Skills" },
  { id: "proof", label: "Proof of work" },
  { id: "portfolio", label: "Portfolio" },
  { id: "services", label: "Services" },
  { id: "history", label: "Work history" },
  { id: "outcomes", label: "Outcomes" },
  { id: "reviews", label: "Reviews" },
  { id: "availability", label: "Availability" },
  { id: "rates", label: "Rates" },
  { id: "similar", label: "Similar talent" },
];

function TalentProfilePage() {
  const tr = useTr();
  const { username } = Route.useParams();
  const query = useTalentProfile(username);

  return (
    <PublicShell>
      <AsyncState query={query} skeleton={<Section><GridSkeleton count={3} /></Section>}>
        {(profile) => (
          <>
            <Section className="pb-6">
              <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_20rem]">
                <div className="space-y-6">
                  <div className="flex flex-wrap items-start gap-4">
                    <Avatar className="size-20">
                      <AvatarFallback className="text-lg">
                        {profile.name.split(" ").map((p) => p[0]).slice(0, 2).join("")}
                      </AvatarFallback>
                    </Avatar>
                    <div className="min-w-0 space-y-2">
                      <h1 className="text-3xl font-semibold tracking-[-0.03em]">{profile.name}</h1>
                      <p className="text-muted-foreground">{tr(profile.title)}</p>
                      <div className="flex flex-wrap items-center gap-2">
                        <VerificationBadge level={profile.verification} />
                        <ProviderBadge type={profile.providerType} />
                        <AvailabilityIndicator status={profile.availability} />
                        <Rating value={profile.rating} count={profile.reviewCount} />
                      </div>
                    </div>
                  </div>

                  <MetaRow
                    items={[
                      {
                        label: "Location",
                        value: (
                          <span className="inline-flex items-center gap-1.5">
                            <MapPin className="size-4" aria-hidden />
                            {profile.location} · {profile.timezone}
                          </span>
                        ),
                      },
                      {
                        label: "Languages",
                        value: (
                          <span className="inline-flex items-center gap-1.5">
                            <Globe className="size-4" aria-hidden />
                            {profile.languages.join(", ")}
                          </span>
                        ),
                      },
                      { label: "Projects", value: `${profile.completedProjects} ${tr("completed")}` },
                      {
                        label: tr("Response time"),
                        value: (
                          <span className="inline-flex items-center gap-1.5">
                            <Clock className="size-4" aria-hidden />
                            {profile.responseTime}
                          </span>
                        ),
                      },
                    ]}
                  />
                </div>

                <Panel padding="lg" className="h-fit space-y-4 lg:sticky lg:top-32">
                  <PriceDisplay price={profile.rates[0]?.price ?? null} suffix="/hr" />
                  <p className="text-xs text-muted-foreground">
                    {profile.availabilityDetail.hoursPerWeek}{tr("h per week available")}{" ·"}{" "}
                    {profile.availabilityDetail.nextOpening}
                  </p>
                  <div className="grid gap-2">
                    <Button type="button" size="lg">
                      {tr("Hire")}{" "}{profile.name.split(" ")[0]}
                    </Button>
                    <ContactActions />
                    <Button type="button" variant="outline">
                      <UserPlus className="size-4" aria-hidden />
                      {tr("Invite to a project")}
                    </Button>
                    <div className="grid grid-cols-2 gap-2">
                      <Button type="button" variant="ghost">
                        <Bookmark className="size-4" aria-hidden />
                        {tr("Save")}
                      </Button>
                      <AskAiButton
                        subject={profile.name}
                        context={[
                          `Fit: ${profile.skills.slice(0, 3).join(", ")} match the problems this profile has solved before.`,
                          `Evidence: ${profile.caseStudies.length} proof-of-work records, ${profile.outcomes[0]?.value} outcomes verified.`,
                          `Risk: ${profile.availability === "booked" ? "currently booked — expect a wait" : "capacity available now"}.`,
                        ]}
                      />
                    </div>
                  </div>
                </Panel>
              </div>
            </Section>

            <SectionNav items={nav} />

            <DetailSection id="about" title={tr("About")}>
              <p className="max-w-3xl text-sm leading-relaxed text-muted-foreground">{profile.about}</p>
            </DetailSection>

            <DetailSection id="skills" title={tr("Skills and verified skills")} muted>
              <div className="grid gap-6 lg:grid-cols-2">
                <div className="flex flex-wrap gap-1.5">
                  {profile.skills.map((skill) => (
                    <Badge key={skill} variant="secondary">
                      {tr(skill)}
                    </Badge>
                  ))}
                </div>
                <div className="space-y-4">
                  {profile.verifiedSkills.map((skill) => (
                    <div key={skill.name} className="space-y-1.5">
                      <div className="flex items-center justify-between text-sm">
                        <span className="font-medium">{tr(skill.name)}</span>
                        <span className="text-xs text-muted-foreground">{tr(skill.verifiedBy)}</span>
                      </div>
                      <Progress value={skill.level} />
                    </div>
                  ))}
                </div>
              </div>
            </DetailSection>

            <DetailSection
              id="proof"
              title={tr("Proof of work")}
              description={tr("Each record carries problem, context, role, approach, deliverables, result, metrics and the evidence behind them.")}
            >
              <div className="grid gap-5">
                {profile.caseStudies.map((study) => (
                  <CaseStudyCard key={study.id} study={study} />
                ))}
              </div>
            </DetailSection>

            <DetailSection id="portfolio" title={tr("Portfolio")} muted>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                {profile.portfolio.map((piece) => (
                  <Panel key={piece.id} interactive className="space-y-2">
                    <p className="text-xs uppercase tracking-wide text-muted-foreground">
                      {tr(piece.category)}
                    </p>
                    <p className="text-sm font-medium">{tr(piece.title)}</p>
                    <p className="text-xs text-muted-foreground">{piece.summary}</p>
                  </Panel>
                ))}
              </div>
            </DetailSection>

            <DetailSection id="services" title={tr("Productised services")}>
              <div className="grid gap-4 md:grid-cols-3">
                {profile.services.map((service) => (
                  <Panel key={service.id} className="space-y-3">
                    <p className="text-sm font-medium">{tr(service.title)}</p>
                    <p className="text-xs text-muted-foreground">
                      {tr("Delivered in")}{" "}{service.deliveryDays}{" "}{tr("days")}
                    </p>
                    <PriceDisplay price={service.price} suffix="from" size="sm" />
                  </Panel>
                ))}
              </div>
            </DetailSection>

            <DetailSection id="history" title={tr("Work history")} muted>
              <div className="space-y-3">
                {profile.workHistory.map((entry) => (
                  <Panel key={entry.id} className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <p className="text-sm font-medium">{tr(entry.title)}</p>
                      <p className="text-xs text-muted-foreground">
                        {entry.client} · {entry.period} · {tr(entry.engagement)}
                      </p>
                    </div>
                    <div className="flex items-center gap-3">
                      <span className="text-xs text-success">{entry.outcome}</span>
                      <Rating value={entry.rating} />
                    </div>
                  </Panel>
                ))}
              </div>
            </DetailSection>

            <DetailSection id="outcomes" title={tr("Outcomes")}>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                {profile.outcomes.map((outcome) => (
                  <StatCard key={outcome.label} label={tr(outcome.label)} value={outcome.value} />
                ))}
              </div>
            </DetailSection>

            <DetailSection id="reviews" title={tr("Reviews")} muted>
              <ReviewList reviews={profile.reviews} />
            </DetailSection>

            <DetailSection id="availability" title={tr("Availability")}>
              <Panel padding="lg" className="max-w-2xl space-y-4">
                <CapacityIndicator pct={profile.availabilityDetail.capacityPct} />
                <MetaRow
                  items={[
                    { label: tr("Hours per week"), value: `${profile.availabilityDetail.hoursPerWeek}h` },
                    {
                      label: tr("Next opening"),
                      value: (
                        <span className="inline-flex items-center gap-1.5">
                          <CalendarClock className="size-4" aria-hidden />
                          {profile.availabilityDetail.nextOpening}
                        </span>
                      ),
                    },
                    { label: tr("Work mode"), value: profile.availabilityDetail.workMode },
                    { label: tr("Success rate"), value: `${profile.successRate}%` },
                  ]}
                />
                <Button type="button" variant="outline" className="w-fit">
                  <Send className="size-4" aria-hidden />
                  {tr("Request a start date")}
                </Button>
              </Panel>
            </DetailSection>

            <DetailSection id="rates" title={tr("Rates")} muted>
              <div className="grid gap-4 md:grid-cols-3">
                {profile.rates.map((rate) => (
                  <Panel key={rate.label} className="space-y-2">
                    <p className="text-sm font-medium">{tr(rate.label)}</p>
                    <PriceDisplay price={rate.price} />
                    <p className="text-xs text-muted-foreground">{rate.note}</p>
                  </Panel>
                ))}
              </div>
            </DetailSection>

            <DetailSection id="similar" title={tr("Similar talent")}>
              <SimilarRail title={tr("Profile")} items={profile.similar} />
            </DetailSection>

            <Container>
              <p className="pb-12 text-xs text-muted-foreground">
                {tr("Profile data is demonstration content while the platform runs on mock services.")}
              </p>
            </Container>
          </>
        )}
      </AsyncState>
    </PublicShell>
  );
}
