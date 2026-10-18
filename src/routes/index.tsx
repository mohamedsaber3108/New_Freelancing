import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { ArrowRight, CornerDownLeft, Mic, Paperclip } from "lucide-react";
import { useState } from "react";

import { DalelMark } from "@/components/brand/dalel-mark";
import { DalelLauncher } from "@/components/dalel/dalel-launcher";
import { CatalogSection } from "@/components/marketing/catalog-section";
import { MarketingFooter } from "@/components/marketing/footer";
import { MarketingNavbar } from "@/components/marketing/navbar";
import { Container, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { WorkGraph } from "@/components/marketing/work-graph";
import { ScrollProgress } from "@/components/motion/motion-kit";
import {
  ProofOfWorkCard,
  ServiceCard,
  SolutionCard,
  TalentCard,
  TeamCard,
} from "@/components/marketplace/cards";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { useI18n } from "@/i18n/provider";
import { caseStudies, journeySteps, solveWays } from "@/features/marketing/content";
import {
  useProofOfWork,
  useServices,
  useSolutions,
  useTalent,
  useTeams,
} from "@/hooks/use-platform-data";
import { useEngagementStore } from "@/stores/engagement-store";

export const Route = createFileRoute("/")({
  head: () =>
    meta(
      "USAM — tell us what you need to get done",
      "Describe the goal in plain language. Dalel routes it to the right expert, service, team or managed outcome — and proves it was delivered.",
      { path: "/" },
    ),
  component: LandingPage,
});

const METRICS = [
  { value: "6 days", label: "median time from problem to funded plan" },
  { value: "94%", label: "of milestones accepted on first review" },
  { value: "38", label: "countries with verified providers" },
];

const AUDIENCES = [
  {
    id: "freelancers",
    eyebrow: "For freelancers",
    title: "Run the business, not just the work.",
    body: "Matched on the problem you solve. Contracts, milestones and payouts in one place.",
    to: "/for-freelancers" as const,
  },
  {
    id: "business",
    eyebrow: "For business",
    title: "Problem in, verified outcome out.",
    body: "Budgets, approvals and delivery under one standard your finance team accepts.",
    to: "/for-business" as const,
  },
  {
    id: "enterprise",
    eyebrow: "For enterprise",
    title: "Workforce, vendors and procurement, unified.",
    body: "Blended capacity, private talent pools, compliance and spend analytics.",
    to: "/enterprise" as const,
  },
];

function LandingPage() {
  const { tr } = useI18n();
  const navigate = useNavigate();
  const [value, setValue] = useState("");
  const setSeed = useEngagementStore((state) => state.setSeed);
  const startDiscovery = (text: string) => {
    const clean = text.trim();
    if (clean) setSeed(clean);
    void navigate({ to: clean ? "/discover" : "/dalel" });
  };

  const talent = useTalent();
  const services = useServices();
  const solutions = useSolutions();
  const teams = useTeams();
  const proof = useProofOfWork();

  return (
    <div className="flex min-h-dvh flex-col bg-background">
      <ScrollProgress />
      <MarketingNavbar />
      <a href="#main-content" className="skip-link">
        {tr("Skip to content")}
      </a>
      <main id="main-content" tabIndex={-1} className="flex-1">
        {/* 01 — Hero: one question */}
        <section className="relative overflow-hidden border-b border-border bg-surface">
          <div className="pointer-events-none absolute inset-0 bg-blueprint" aria-hidden />
          <Container className="relative grid items-center gap-14 py-20 lg:grid-cols-[1.05fr_0.95fr] lg:py-28">
            <div className="animate-fade-in">
              <h1
                className="text-balance text-[2.6rem] font-semibold leading-[1.05] tracking-[-0.04em] sm:text-6xl"
              >
                {tr("What are you trying to achieve?")}
              </h1>
              <p className="mt-6 max-w-lg text-lg text-muted-foreground">
                {tr("Say it in one sentence. Dalel finds the right way to get it done.")}
              </p>

              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  startDiscovery(value);
                }}
                className="mt-9 rounded-lg border border-border bg-background p-3 shadow-soft"
              >
                <label htmlFor="hero-intent" className="sr-only">
                  {tr("What are you trying to achieve?")}
                </label>
                <Textarea
                  id="hero-intent"
                  rows={2}
                  value={value}
                  onChange={(e) => setValue(e.target.value)}
                  placeholder={tr("e.g. I need to launch an ecommerce store before Ramadan")}
                  className="resize-none border-0 bg-transparent px-1 text-base shadow-none focus-visible:ring-0"
                />
                <div className="flex items-center justify-between gap-2 px-1 pt-1">
                  <div className="flex items-center gap-1 text-muted-foreground">
                    <Button type="button" variant="ghost" size="icon" aria-label={tr("Attach a file")} asChild>
                      <Link to="/discover">
                        <Paperclip className="size-4" aria-hidden />
                      </Link>
                    </Button>
                    <Button type="button" variant="ghost" size="icon" aria-label={tr("Speak instead")} asChild>
                      <Link to="/discover">
                        <Mic className="size-4" aria-hidden />
                      </Link>
                    </Button>
                  </div>
                  <Button type="submit">
                    {tr("Start with a problem")}
                    <CornerDownLeft className="size-4 rtl:-scale-x-100" aria-hidden />
                  </Button>
                </div>
              </form>

              <div className="mt-4 flex flex-wrap items-center gap-3">
                <Button asChild variant="ghost" size="sm">
                  <Link to="/talent">
                    {tr("Explore talent")}
                    <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
                  </Link>
                </Button>
                <Button asChild variant="ghost" size="sm">
                  <Link to="/features">
                    {tr("Explore all features")}
                    <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
                  </Link>
                </Button>
                <span className="inline-flex items-center gap-1.5 text-xs text-muted-foreground">
                  <DalelMark className="size-3.5 text-primary" tone="brand" />
                  {tr("Guided by Dalel")}
                </span>
              </div>
            </div>

            <WorkGraph className="mx-auto" />
          </Container>
        </section>

        {/* 02 — Proof, quietly */}
        <section className="border-b border-border">
          <Container className="grid gap-8 py-10 sm:grid-cols-3">
            {METRICS.map((metric) => (
              <div key={metric.label}>
                <p className="text-3xl font-semibold tracking-[-0.03em] tabular-nums">{tr(metric.value)}</p>
                <p className="mt-1.5 text-sm text-muted-foreground">{tr(metric.label)}</p>
              </div>
            ))}
          </Container>
        </section>

        {/* 03 — The new way, as one editorial band */}
        <Section muted>
          <div className="grid gap-12 lg:grid-cols-[0.9fr_1.1fr]">
            <div>
              <p className="text-xs font-medium uppercase tracking-[0.18em] text-primary">
                {tr("The new way to get work done")}
              </p>
              <h2 className="mt-4 text-balance text-3xl font-semibold tracking-[-0.03em] sm:text-4xl">
                {tr("You bring the problem. The platform brings the shape.")}
              </h2>
              <p className="mt-5 text-muted-foreground">
                {tr("No job post. No spec. No guessing which category you belong in.")}
              </p>
              <Button asChild variant="ghost" className="mt-6 -ms-3">
                <Link to="/how-it-works">
                  {tr("See how it works")}
                  <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
                </Link>
              </Button>
            </div>
            <ol className="relative space-y-0">
              {journeySteps.slice(0, 6).map((step, index) => (
                <li
                  key={step.label}
                  className="grid grid-cols-[3rem_1fr] items-start gap-4 border-t border-border py-5 last:border-b"
                >
                  <span className="text-xs font-medium tabular-nums text-primary">
                    {String(index + 1).padStart(2, "0")}
                  </span>
                  <div>
                    <p className="font-medium">{tr(step.label)}</p>
                    <p className="mt-1 text-sm text-muted-foreground">{tr(step.body)}</p>
                  </div>
                </li>
              ))}
            </ol>
          </div>
        </Section>

        {/* 04 — Choose how you want to work */}
        <Section>
          <SectionIntro
            eyebrow={tr("Choose how you want to work")}
            title={tr("Five ways. Dalel picks, you decide.")}
          />
          <ul className="mt-10 grid gap-px overflow-hidden rounded-lg border border-border bg-border sm:grid-cols-2 lg:grid-cols-5">
            {solveWays.map((way) => (
              <li key={way.id}>
                <Link
                  to={way.to}
                  className="focus-ring group flex h-full flex-col bg-card p-6 transition-colors hover:bg-accent"
                >
                  <way.icon className="size-5 text-primary" aria-hidden />
                  <h3 className="mt-6 text-sm font-semibold">{tr(way.title)}</h3>
                  <p className="mt-2 text-sm text-muted-foreground">{tr(way.body)}</p>
                </Link>
              </li>
            ))}
          </ul>
        </Section>

        {/* 05 — Dalel */}
        <Section muted id="dalel">
          <div className="grid items-center gap-10 lg:grid-cols-[1.1fr_0.9fr]">
            <div>
              <p className="inline-flex items-center gap-2 text-xs font-medium uppercase tracking-[0.18em] text-primary">
                <DalelMark className="size-4" tone="brand" />
                Dalel
              </p>
              <h2 className="mt-4 text-balance text-3xl font-semibold tracking-[-0.03em] sm:text-4xl">
                {tr("An AI guide that answers “what should I actually do?”")}
              </h2>
              <p className="mt-5 max-w-xl text-muted-foreground">
                {tr(
                  "It reads the goal, asks the few things that matter, and comes back with the delivery shape, the budget band, the timeline — and why.",
                )}
              </p>
              <div className="mt-7 flex flex-wrap gap-3">
                <Button asChild>
                  <Link to="/dalel">{tr("Meet Dalel")}</Link>
                </Button>
                <Button asChild variant="outline">
                  <Link to="/discover">{tr("Try it on my problem")}</Link>
                </Button>
              </div>
            </div>
            <ul className="space-y-3">
              {[
                ["Understands", "“Launch an ecommerce store before Ramadan.”"],
                ["Clarifies", "Catalogue size? Payments? Who runs it after launch?"],
                ["Recommends", "E-commerce Launch solution · 6 weeks · $18k–24k"],
                ["Explains", "Why this shape beats hiring three freelancers separately."],
              ].map(([label, text]) => (
                <li key={label} className="rounded-lg border border-border bg-card px-5 py-4">
                  <p className="text-xs font-medium uppercase tracking-[0.14em] text-muted-foreground">
                    {tr(label)}
                  </p>
                  <p className="mt-1.5 text-sm">{tr(text)}</p>
                </li>
              ))}
            </ul>
          </div>
        </Section>

        {/* 06 — Proof of work as the hero */}
        <Section id="outcomes">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <SectionIntro
              eyebrow={tr("Proof of work")}
              title={tr("Real work, evidenced.")}
              body={tr("Every accepted milestone files a record you can show anyone — including finance.")}
            />
            <Button asChild variant="ghost">
              <Link to="/case-studies">
                {tr("All outcomes")}
                <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
              </Link>
            </Button>
          </div>
          <div className="mt-8">
            <CatalogSection query={proof} limit={3} keyOf={(p) => p.id} render={(p) => <ProofOfWorkCard proof={p} />} />
          </div>
        </Section>

        {/* 07 — Talent */}
        <Section muted id="talent">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <SectionIntro eyebrow={tr("Talent")} title={tr("People with proof behind them.")} />
            <Button asChild variant="ghost">
              <Link to="/talent">
                {tr("See all talent")}
                <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
              </Link>
            </Button>
          </div>
          <div className="mt-8">
            <CatalogSection query={talent} limit={3} keyOf={(p) => p.id} render={(p) => <TalentCard provider={p} />} />
          </div>
        </Section>

        {/* 08 — Services */}
        <Section id="services">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <SectionIntro eyebrow={tr("Services")} title={tr("Packaged work, priced before you commit.")} />
            <Button asChild variant="ghost">
              <Link to="/services">
                {tr("Browse services")}
                <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
              </Link>
            </Button>
          </div>
          <div className="mt-8">
            <CatalogSection query={services} limit={3} keyOf={(s) => s.id} render={(s) => <ServiceCard service={s} />} />
          </div>
        </Section>

        {/* 09 — Solutions */}
        <Section muted id="solutions">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <SectionIntro eyebrow={tr("Solutions")} title={tr("Bigger problems, one accountable programme.")} />
            <Button asChild variant="ghost">
              <Link to="/solutions">
                {tr("See solutions")}
                <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
              </Link>
            </Button>
          </div>
          <div className="mt-8">
            <CatalogSection query={solutions} limit={3} keyOf={(s) => s.id} render={(s) => <SolutionCard solution={s} />} />
          </div>
        </Section>

        {/* 10 — Teams */}
        <Section>
          <div className="flex flex-wrap items-end justify-between gap-4">
            <SectionIntro eyebrow={tr("Teams")} title={tr("Squads composed around one outcome.")} />
            <Button asChild variant="ghost">
              <Link to="/teams">
                {tr("See teams")}
                <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
              </Link>
            </Button>
          </div>
          <div className="mt-8">
            <CatalogSection query={teams} limit={3} keyOf={(t) => t.id} render={(t) => <TeamCard team={t} />} />
          </div>
        </Section>

        {/* 11 — Audiences, as bands not cards */}
        <Section muted>
          <div className="overflow-hidden rounded-lg border border-border bg-card">
            {AUDIENCES.map((audience) => (
              <Link
                key={audience.id}
                to={audience.to}
                className="focus-ring group grid gap-3 border-b border-border p-8 transition-colors last:border-b-0 hover:bg-accent lg:grid-cols-[12rem_1fr_2rem] lg:items-center lg:gap-8"
              >
                <p className="text-xs font-medium uppercase tracking-[0.18em] text-primary">
                  {tr(audience.eyebrow)}
                </p>
                <div>
                  <h3 className="text-xl font-semibold tracking-[-0.02em]">{tr(audience.title)}</h3>
                  <p className="mt-2 text-sm text-muted-foreground">{tr(audience.body)}</p>
                </div>
                <ArrowRight
                  className="size-5 text-muted-foreground transition-transform group-hover:translate-x-1 rtl:rotate-180"
                  aria-hidden
                />
              </Link>
            ))}
          </div>
        </Section>

        {/* 12 — Trust, as a compact statement row */}
        <Section>
          <div className="grid gap-10 lg:grid-cols-[0.8fr_1.2fr]">
            <SectionIntro eyebrow={tr("Trust & quality")} title={tr("Protection that runs quietly.")} />
            <dl className="grid gap-x-10 gap-y-6 sm:grid-cols-2">
              {[
                ["Verified providers", "Identity, business and enterprise verification tiers."],
                ["Funded milestones", "Money is held before work begins, released on acceptance."],
                ["Structured QA", "Review gates before anything reaches you for sign-off."],
                ["Evidence, not adjectives", "Reviews weighted by verified delivery."],
              ].map(([term, description]) => (
                <div key={term} className="border-t border-border pt-4">
                  <dt className="text-sm font-semibold">{tr(term)}</dt>
                  <dd className="mt-1.5 text-sm text-muted-foreground">{tr(description)}</dd>
                </div>
              ))}
            </dl>
          </div>
        </Section>

        {/* 13 — Outcomes */}
        <Section muted>
          <div className="flex flex-wrap items-end justify-between gap-4">
            <SectionIntro eyebrow={tr("Case studies")} title={tr("Results, not testimonials.")} />
            <Button asChild variant="ghost">
              <Link to="/case-studies">
                {tr("All case studies")}
                <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
              </Link>
            </Button>
          </div>
          <div className="mt-10 grid gap-px overflow-hidden rounded-lg border border-border bg-border lg:grid-cols-3">
            {caseStudies.slice(0, 3).map((study) => (
              <article key={study.slug} className="bg-card p-7">
                <Badge variant="secondary">{tr(study.sector)}</Badge>
                <h3 className="mt-5 text-base font-semibold tracking-[-0.02em]">{tr(study.title)}</h3>
                <p className="mt-3 text-sm text-muted-foreground">{tr(study.problem)}</p>
                <p className="mt-6 text-2xl font-semibold tracking-[-0.02em] text-primary">
                  {tr(study.metric)}
                </p>
              </article>
            ))}
          </div>
        </Section>

        {/* 14 — Final AI CTA */}
        <section className="border-t border-border bg-primary text-primary-foreground">
          <div className="relative overflow-hidden">
            <div className="pointer-events-none absolute inset-0 bg-blueprint opacity-40" aria-hidden />
            <Container className="relative py-20 text-center">
              <h2 className="text-balance text-3xl font-semibold tracking-[-0.03em] sm:text-5xl">
                {tr("What are you trying to solve?")}
              </h2>
              <p className="mx-auto mt-5 max-w-xl text-primary-foreground/75">
                {tr("One sentence is enough to start. Nothing is committed until you approve it.")}
              </p>
              <div className="mt-9 flex flex-wrap justify-center gap-3">
                <Button asChild size="lg" variant="secondary">
                  <Link to="/dalel">{tr("Ask Dalel")}</Link>
                </Button>
                <Button
                  asChild
                  size="lg"
                  variant="outline"
                  className="border-primary-foreground/30 bg-transparent text-primary-foreground hover:bg-primary-foreground/10 hover:text-primary-foreground"
                >
                  <Link to="/explore">{tr("Explore the platform")}</Link>
                </Button>
              </div>
            </Container>
          </div>
        </section>
      </main>
      <DalelLauncher />
      <MarketingFooter />
    </div>
  );
}
