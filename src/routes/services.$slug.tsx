import { useState } from "react";
import { createFileRoute, Link } from "@tanstack/react-router";
import { Clock, Star } from "lucide-react";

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
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import { Panel, Rating, VerificationBadge } from "@/design-system/primitives";
import {
  AskAiButton,
  ContactActions,
  DetailSection,
  List,
  MetaRow,
  ReviewList,
  SectionNav,
  SimilarRail,
} from "@/features/offering/offering-kit";
import { ServiceCustomizer } from "@/features/offering/service-customizer";
import { useServiceOffering } from "@/hooks/use-platform-data";
import { PublicShell } from "@/layouts/public-shell";
import type { ServicePackage } from "@/types/offering";
import { useTr } from "@/i18n/provider";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/services/$slug")({
  validateSearch: validateLangSearch,
  loaderDeps: langDeps,
  loader: catalogLoader<{ slug: string }>("service", (p) => p.slug),
  staleTime: CATALOG_STALE_MS,
  head: ({ loaderData }) =>
    catalogHead(loaderData, {
      title: headText("Service — packages, scope and delivery"),
      description: "A productised service with clear packages, add-ons, requirements, process, examples and reviews.",
    }),
  component: ServiceDetailPage,
});

const nav = [
  { id: "configure", label: "Configure" },
  { id: "included", label: "What's included" },
  { id: "requirements", label: "Requirements" },
  { id: "process", label: "Process" },
  { id: "examples", label: "Examples" },
  { id: "reviews", label: "Reviews" },
  { id: "faq", label: "FAQ" },
  { id: "related", label: "Related" },
];

function ServiceDetailPage() {
  const tr = useTr();
  const { slug } = Route.useParams();
  const query = useServiceOffering(slug);
  const [packageId, setPackageId] = useState<ServicePackage["id"]>("standard");

  return (
    <PublicShell>
      <AsyncState query={query} skeleton={<Section><GridSkeleton count={3} /></Section>}>
        {(service) => (
          <>
            <Section className="pb-6">
              <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_20rem]">
                <div className="space-y-5">
                  <Badge variant="secondary">{tr(service.category)}</Badge>
                  <h1 className="text-3xl font-semibold tracking-[-0.03em] sm:text-4xl">
                    {tr(service.title)}
                  </h1>
                  <p className="max-w-2xl text-muted-foreground">{service.summary}</p>
                  <div className="flex flex-wrap items-center gap-3">
                    <Rating value={service.rating} count={service.reviewCount} />
                    <Badge variant="outline" className="text-[11px]">
                      <Clock className="size-3.5" aria-hidden />
                      {tr("From")}{" "}{service.packages[0]?.deliveryDays ?? 7}{" "}{tr("days")}
                    </Badge>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Button asChild size="lg">
                      <a href="#configure">{tr("Configure and price it")}</a>
                    </Button>
                    <ContactActions label={tr("Message the provider")} />
                    <AskAiButton
                      subject={service.title}
                      context={[
                        "Is this scope enough for the outcome I described?",
                        "How does this compare with hiring a specialist directly?",
                        "What usually causes this service to run long?",
                      ]}
                    />
                  </div>
                  <div className="grid gap-3 sm:grid-cols-3">
                    {service.gallery.map((item) => (
                      <div
                        key={item.id}
                        className="flex h-28 items-end rounded-xl border border-border bg-gradient-to-br from-primary/10 to-muted p-3 text-xs text-muted-foreground"
                      >
                        {tr(item.caption)}
                      </div>
                    ))}
                  </div>
                </div>

                <Panel padding="lg" className="h-fit space-y-4">
                  <p className="text-xs uppercase tracking-wide text-muted-foreground">{tr("Provider")}</p>
                  <div className="space-y-1">
                    <Link
                      to="/talent/$username"
                      params={{ username: service.provider.slug }}
                      className="focus-ring text-base font-semibold hover:underline"
                    >
                      {service.provider.name}
                    </Link>
                    <p className="text-sm text-muted-foreground">{tr(service.provider.title)}</p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <VerificationBadge level={service.provider.verification} />
                    <Rating value={service.provider.rating} count={service.provider.reviewCount} />
                  </div>
                  <p className="text-xs text-muted-foreground">
                    {tr("Typically responds in")}{" "}{service.provider.responseTime}.
                  </p>
                </Panel>
              </div>
            </Section>

            <SectionNav items={nav} />

            <DetailSection
              id="configure"
              title={tr("Build your scope")}
              description={tr("Pick a package, adjust the quantity, timeline and add-ons. The price updates as you go.")}
            >
              <ServiceCustomizer
                offering={service}
                packageId={packageId}
                onPackageChange={setPackageId}
              />
            </DetailSection>

            <DetailSection id="included" title={tr("What's included")} muted>
              <div className="grid gap-6 md:grid-cols-2">
                <List label={tr("Deliverables")} items={service.deliverables} />
                <div className="space-y-2">
                  <p className="text-xs uppercase tracking-wide text-muted-foreground">{tr("Description")}</p>
                  <p className="text-sm text-muted-foreground">{tr(service.description)}</p>
                </div>
              </div>
            </DetailSection>

            <DetailSection
              id="requirements"
              title={tr("What the provider needs from you")}
              description={tr("Missing inputs are the most common reason delivery slips.")}
            >
              <Panel padding="lg">
                <List label={tr("Before kickoff")} items={service.requirements} />
              </Panel>
            </DetailSection>

            <DetailSection id="process" title={tr("How delivery runs")} muted>
              <ol className="grid gap-4 md:grid-cols-2">
                {service.process.map((step, index) => (
                  <li key={step.label}>
                    <Panel className="h-full space-y-2">
                      <span className="text-xs font-semibold text-primary">{tr("Step")}{" "}{index + 1}</span>
                      <p className="font-medium">{tr(step.label)}</p>
                      <p className="text-sm text-muted-foreground">{tr(step.body)}</p>
                    </Panel>
                  </li>
                ))}
              </ol>
            </DetailSection>

            <DetailSection id="examples" title={tr("Past deliveries")}>
              <div className="grid gap-4 md:grid-cols-3">
                {service.examples.map((example) => (
                  <Panel key={example.id} className="space-y-2">
                    <p className="font-medium">{tr(example.title)}</p>
                    <p className="inline-flex gap-2 text-sm text-success">
                      <Star className="mt-0.5 size-4 shrink-0" aria-hidden />
                      {example.result}
                    </p>
                  </Panel>
                ))}
              </div>
            </DetailSection>

            <DetailSection
              id="reviews"
              title={tr("Reviews")}
              description={`${service.reviewCount} ${tr("verified buyers rated this service")} ${service.rating.toFixed(1)}.`}
              muted
            >
              <ReviewList reviews={service.reviews} />
            </DetailSection>

            <DetailSection id="faq" title={tr("Questions buyers ask")}>
              <Accordion type="single" collapsible className="max-w-3xl">
                {service.faq.map((entry, index) => (
                  <AccordionItem key={entry.question} value={`faq-${index}`}>
                    <AccordionTrigger>{tr(entry.question)}</AccordionTrigger>
                    <AccordionContent>{tr(entry.answer)}</AccordionContent>
                  </AccordionItem>
                ))}
              </Accordion>
            </DetailSection>

            <DetailSection id="related" title={tr("Related services")} muted>
              <SimilarRail title={tr("Service")} items={service.related} />
              <div className="mt-6">
                <MetaRow
                  items={[
                    { label: "Rating", value: service.rating.toFixed(1) },
                    { label: "Reviews", value: service.reviewCount },
                    { label: "Packages", value: service.packages.length },
                    { label: "Add-ons", value: service.addons.length },
                  ]}
                />
              </div>
            </DetailSection>
          </>
        )}
      </AsyncState>
    </PublicShell>
  );
}
