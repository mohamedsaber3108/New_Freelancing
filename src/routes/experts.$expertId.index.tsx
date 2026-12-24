import { createFileRoute, Link } from "@tanstack/react-router";
import { Clock, Globe, MessageSquare } from "lucide-react";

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
import { Panel, PriceDisplay, Rating, VerificationBadge } from "@/design-system/primitives";
import {
  AskAiButton,
  ContactActions,
  DetailSection,
  MetaRow,
  ReviewList,
  SectionNav,
  SimilarRail,
} from "@/features/offering/offering-kit";
import { useExpertProfile } from "@/hooks/use-platform-data";
import { PublicShell } from "@/layouts/public-shell";
import { useTr } from "@/i18n/provider";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/experts/$expertId/")({
  validateSearch: validateLangSearch,
  loaderDeps: langDeps,
  loader: catalogLoader<{ expertId: string }>("expert", (p) => p.expertId),
  staleTime: CATALOG_STALE_MS,
  head: ({ loaderData }) =>
    catalogHead(loaderData, {
      title: headText("Expert — consultations, credentials and availability"),
      description: "Book a diagnosis session with a verified expert and leave with a written recommendation and next steps.",
    }),
  component: ExpertDetailPage,
});

const nav = [
  { id: "about", label: "About" },
  { id: "consultations", label: "Consultations" },
  { id: "availability", label: "Availability" },
  { id: "credentials", label: "Credentials" },
  { id: "reviews", label: "Reviews" },
  { id: "related", label: "Similar experts" },
];

function ExpertDetailPage() {
  const tr = useTr();
  const { expertId } = Route.useParams();
  const query = useExpertProfile(expertId);

  return (
    <PublicShell>
      <AsyncState query={query} skeleton={<Section><GridSkeleton count={3} /></Section>}>
        {(expert) => (
          <>
            <Section className="pb-6">
              <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_20rem]">
                <div className="space-y-5">
                  <div className="flex flex-wrap items-start gap-4">
                    <Avatar className="size-20">
                      <AvatarFallback className="text-lg">
                        {expert.name.split(" ").map((part) => part[0]).slice(0, 2).join("")}
                      </AvatarFallback>
                    </Avatar>
                    <div className="space-y-2">
                      <h1 className="text-3xl font-semibold tracking-[-0.03em]">{expert.name}</h1>
                      <p className="text-muted-foreground">{tr(expert.title)}</p>
                      <div className="flex flex-wrap items-center gap-2">
                        <VerificationBadge level={expert.verification} />
                        <Badge variant="secondary">{expert.specialty}</Badge>
                        <Rating value={expert.rating} count={expert.reviewCount} />
                      </div>
                    </div>
                  </div>
                  <MetaRow
                    items={[
                      { label: "Sessions", value: expert.sessions },
                      {
                        label: "Responds",
                        value: (
                          <span className="inline-flex items-center gap-1.5">
                            <Clock className="size-3.5" aria-hidden />
                            {expert.responseTime}
                          </span>
                        ),
                      },
                      {
                        label: "Languages",
                        value: (
                          <span className="inline-flex items-center gap-1.5">
                            <Globe className="size-3.5" aria-hidden />
                            {expert.languages.join(", ")}
                          </span>
                        ),
                      },
                      { label: "Timezone", value: expert.timezone },
                    ]}
                  />
                </div>

                <Panel padding="lg" className="h-fit space-y-3">
                  <p className="text-xs uppercase tracking-wide text-muted-foreground">{tr("Book a session")}</p>
                  <PriceDisplay
                    price={expert.consultationTypes[0]?.price ?? null}
                    suffix={`/${expert.consultationTypes[0]?.durationMinutes ?? 45} min`}
                  />
                  <Button asChild size="lg" className="w-full">
                    <Link to="/experts/$expertId/book" params={{ expertId: expert.slug }}>
                      {tr("Choose a time")}
                    </Link>
                  </Button>
                  <ContactActions label={tr("Ask a question first")} />
                  <AskAiButton
                    subject={expert.name}
                    context={[
                      "Is a consultation the right first step for my problem?",
                      "Which session type fits what I described?",
                      "What should I prepare before the call?",
                    ]}
                  />
                </Panel>
              </div>
            </Section>

            <SectionNav items={nav} />

            <DetailSection id="about" title={tr("About")}>
              <Panel padding="lg" className="space-y-4">
                <p className="text-sm text-muted-foreground">{expert.about}</p>
                <div className="flex flex-wrap gap-2">
                  {expert.focusAreas.map((area) => (
                    <Badge key={area} variant="outline">
                      {area}
                    </Badge>
                  ))}
                </div>
              </Panel>
            </DetailSection>

            <DetailSection
              id="consultations"
              title={tr("Session types")}
              description={tr("Every session ends with a written deliverable, not just a conversation.")}
              muted
            >
              <div className="grid gap-4 md:grid-cols-3">
                {expert.consultationTypes.map((type) => (
                  <Panel key={type.id} className="flex h-full flex-col gap-3">
                    <p className="font-medium">{tr(type.label)}</p>
                    <PriceDisplay price={type.price} suffix={`/${type.durationMinutes} min`} />
                    <p className="text-sm text-muted-foreground">{tr(type.description)}</p>
                    <p className="mt-auto inline-flex gap-2 text-xs text-success">
                      <MessageSquare className="mt-0.5 size-3.5 shrink-0" aria-hidden />
                      {type.deliverable}
                    </p>
                    <Button asChild size="sm">
                      <Link to="/experts/$expertId/book" params={{ expertId: expert.slug }}>
                        {tr("Book this")}
                      </Link>
                    </Button>
                  </Panel>
                ))}
              </div>
            </DetailSection>

            <DetailSection id="availability" title={tr("Next available times")}>
              <div className="grid gap-4 md:grid-cols-3 lg:grid-cols-5">
                {expert.availability.map((day) => (
                  <Panel key={day.date} className="space-y-2">
                    <p className="text-sm font-medium">{tr(day.label)}</p>
                    <ul className="space-y-1.5">
                      {day.slots.map((slot) => (
                        <li
                          key={slot.id}
                          className={
                            slot.taken
                              ? "text-xs text-muted-foreground line-through"
                              : "text-xs text-foreground"
                          }
                        >
                          {slot.time}
                        </li>
                      ))}
                    </ul>
                  </Panel>
                ))}
              </div>
            </DetailSection>

            <DetailSection id="credentials" title={tr("Credentials")} muted>
              <div className="grid gap-4 md:grid-cols-2">
                {expert.credentials.map((credential) => (
                  <Panel key={credential.label} className="space-y-1.5">
                    <p className="font-medium">{tr(credential.label)}</p>
                    <p className="text-sm text-muted-foreground">{credential.detail}</p>
                  </Panel>
                ))}
              </div>
            </DetailSection>

            <DetailSection id="reviews" title={tr("What clients said")}>
              <ReviewList reviews={expert.reviews} />
            </DetailSection>

            <DetailSection id="related" title={tr("Similar experts")} muted>
              <SimilarRail title={tr("Expert")} items={expert.related} />
            </DetailSection>
          </>
        )}
      </AsyncState>
    </PublicShell>
  );
}
