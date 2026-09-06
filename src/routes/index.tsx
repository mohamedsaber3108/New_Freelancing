import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { motion } from "motion/react";
import { ArrowRight, Quote, Sparkles } from "lucide-react";

import { fadeUp, stagger } from "@/animations/presets";
import { AIComposer } from "@/components/ai/ai-components";
import { CatalogSection } from "@/components/marketing/catalog-section";
import { MarketingFooter } from "@/components/marketing/footer";
import { MarketingNavbar } from "@/components/marketing/navbar";
import {
  CTABanner,
  Container,
  FeatureGrid,
  NumberedTimeline,
  Section,
  SectionIntro,
  meta,
} from "@/components/marketing/page-kit";
import { WorkGraph } from "@/components/marketing/work-graph";
import { ScrollProgress } from "@/components/motion/motion-kit";
import { Scene3D } from "@/components/three/scene-3d";
import { useEngagementStore } from "@/stores/engagement-store";
import {
  ProofOfWorkCard,
  ServiceCard,
  SolutionCard,
  TalentCard,
  TeamCard,
} from "@/components/marketplace/cards";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  businessFlow,
  caseStudies,
  discoverySteps,
  enterprisePillars,
  freelancerBenefits,
  journeySteps,
  solveWays,
  testimonials,
  trustPillars,
} from "@/features/marketing/content";
import {
  useProofOfWork,
  useServices,
  useSolutions,
  useTalent,
  useTeams,
} from "@/hooks/use-platform-data";

export const Route = createFileRoute("/")({
  head: () =>
    meta(
      "Ovria — tell us what you need to get done",
      "Describe the problem in plain language. AI discovery routes it to the right expert, service, team or managed outcome — and proves it was delivered.",
    ),
  component: LandingPage,
});

function LandingPage() {
  const navigate = useNavigate();
  const setSeed = useEngagementStore((state) => state.setSeed);
  const startDiscovery = (text: string) => {
    setSeed(text);
    void navigate({ to: "/discover" });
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
        Skip to content
      </a>
      <main id="main-content" tabIndex={-1} className="flex-1">
        {/* Hero */}
        <section className="relative overflow-hidden border-b border-border/70">
          <div
            className="pointer-events-none absolute -top-56 start-1/4 size-[42rem] rounded-full opacity-20 blur-3xl bg-gradient-brand"
            aria-hidden
          />
          <Container className="relative grid items-center gap-12 py-16 lg:grid-cols-[1.05fr_1fr] lg:py-24">
            <motion.div initial="hidden" animate="visible" variants={stagger(0.08)}>
              <motion.div variants={fadeUp}>
                <Badge variant="secondary" className="mb-5 rounded-full px-3 py-1">
                  <Sparkles className="size-3.5" aria-hidden />
                  Problem-first, outcome-verified
                </Badge>
              </motion.div>
              <motion.h1
                variants={fadeUp}
                className="text-balance text-4xl font-semibold tracking-[-0.04em] sm:text-6xl"
              >
                Tell us what you need to get done.
              </motion.h1>
              <motion.p
                variants={fadeUp}
                className="mt-6 max-w-xl text-lg leading-relaxed text-muted-foreground"
              >
                You describe the problem. AI understands it. The platform finds the right way to
                solve it — an expert, a packaged service, an assembled team or a fully managed
                outcome — and proves the result at the end.
              </motion.p>
              <motion.div variants={fadeUp} className="mt-8 flex flex-wrap gap-3">
                <Button asChild size="lg">
                  <Link to="/discover">
                    Tell us what you need
                    <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
                  </Link>
                </Button>
                <Button asChild size="lg" variant="outline">
                  <Link to="/talent">Explore talent</Link>
                </Button>
              </motion.div>
              <motion.div variants={fadeUp} className="mt-10 max-w-xl">
                <AIComposer onSubmit={startDiscovery} placeholder="e.g. I need to launch an ecommerce store" />
              </motion.div>
            </motion.div>
            <Scene3D
              variant="work-graph"
              label="AI work graph connecting talent, services, solutions, teams and verified outcomes"
              className="mx-auto aspect-square w-full max-w-xl"
              fallback={<WorkGraph className="mx-auto" />}
            />
          </Container>
        </section>

        {/* 2 — ways to solve */}
        <Section muted>
          <SectionIntro
            eyebrow="Routing"
            title="One problem. Multiple ways to solve it."
            body="The right shape depends on urgency, budget and how much you want to own. Discovery makes the trade-off explicit instead of assuming it."
          />
          <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            {solveWays.map((way) => (
              <Link
                key={way.id}
                to={way.to}
                className="focus-ring group rounded-2xl border border-border/70 bg-card p-5 transition-colors hover:border-primary/40"
              >
                <way.icon className="size-5 text-primary" aria-hidden />
                <h3 className="mt-4 text-sm font-semibold">{way.title}</h3>
                <p className="mt-2 text-sm text-muted-foreground">{way.body}</p>
              </Link>
            ))}
          </div>
        </Section>

        {/* 3 — AI discovery */}
        <Section>
          <SectionIntro
            eyebrow="AI discovery"
            title="“I need to launch an ecommerce store.”"
            body="Watch a sentence become a funded plan."
          />
          <motion.ol
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, amount: 0.2 }}
            variants={stagger(0.08)}
            className="mt-10 grid gap-3 lg:grid-cols-6"
          >
            {discoverySteps.map((step, index) => (
              <motion.li
                key={step.id}
                variants={fadeUp}
                className="relative rounded-2xl border border-border/70 bg-card p-5"
              >
                <span className="text-xs uppercase tracking-[0.16em] text-primary">
                  {String(index + 1).padStart(2, "0")}
                </span>
                <p className="mt-2 text-sm font-semibold">{step.label}</p>
                <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{step.body}</p>
              </motion.li>
            ))}
          </motion.ol>
        </Section>

        {/* 4 — talent */}
        <Section muted id="talent">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <SectionIntro eyebrow="Talent" title="People with proof behind them." />
            <Button asChild variant="ghost">
              <Link to="/talent">
                See all talent
                <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
              </Link>
            </Button>
          </div>
          <div className="mt-8">
            <CatalogSection query={talent} limit={3} keyOf={(p) => p.id} render={(p) => <TalentCard provider={p} />} />
          </div>
        </Section>

        {/* 5 — services */}
        <Section id="services">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <SectionIntro
              eyebrow="Services"
              title="Packaged work, priced before you commit."
              body="Basic, standard and premium tiers — each with scope, delivery window and acceptance criteria."
            />
            <Button asChild variant="ghost">
              <Link to="/services">
                Browse services
                <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
              </Link>
            </Button>
          </div>
          <div className="mt-8">
            <CatalogSection query={services} limit={3} keyOf={(s) => s.id} render={(s) => <ServiceCard service={s} />} />
          </div>
        </Section>

        {/* 6 — solutions */}
        <Section muted id="solutions">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <SectionIntro
              eyebrow="Solutions"
              title="Outcome-based programs."
              body="MVP launch, e-commerce launch, AI customer support, marketing growth, data analytics, automation."
            />
            <Button asChild variant="ghost">
              <Link to="/solutions">
                See solutions
                <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
              </Link>
            </Button>
          </div>
          <div className="mt-8">
            <CatalogSection query={solutions} limit={3} keyOf={(s) => s.id} render={(s) => <SolutionCard solution={s} />} />
          </div>
        </Section>

        {/* 7 — teams */}
        <Section>
          <div className="flex flex-wrap items-end justify-between gap-4">
            <SectionIntro eyebrow="Teams" title="Squads composed around one outcome." />
            <Button asChild variant="ghost">
              <Link to="/teams">
                See teams
                <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
              </Link>
            </Button>
          </div>
          <div className="mt-8">
            <CatalogSection query={teams} limit={3} keyOf={(t) => t.id} render={(t) => <TeamCard team={t} />} />
          </div>
        </Section>

        {/* 8 — proof of work */}
        <Section muted id="outcomes">
          <SectionIntro
            eyebrow="Proof of work"
            title="Problem. Work. Evidence. Result."
            body="Every accepted milestone files a record you can show anyone — including finance."
          />
          <div className="mt-8">
            <CatalogSection query={proof} limit={3} keyOf={(p) => p.id} render={(p) => <ProofOfWorkCard proof={p} />} />
          </div>
        </Section>

        {/* 9 — how it works */}
        <Section>
          <SectionIntro eyebrow="How it works" title="Seven steps, nothing left to memory." />
          <NumberedTimeline steps={journeySteps} />
        </Section>

        {/* 10 — freelancers */}
        <Section muted>
          <SectionIntro
            eyebrow="For freelancers"
            title="An operating system for independent work."
            body="Find work, package services, run the business, get paid, grow reputation from verified outcomes."
          />
          <FeatureGrid items={freelancerBenefits} />
          <Button asChild variant="ghost" className="mt-8">
            <Link to="/for-freelancers">
              Explore Freelancer OS
              <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
            </Link>
          </Button>
        </Section>

        {/* 11 — business */}
        <Section>
          <SectionIntro eyebrow="For business" title="Problem in, verified outcome out." />
          <NumberedTimeline steps={businessFlow.map((step) => ({ label: step.title, body: step.body }))} />
          <Button asChild variant="ghost" className="mt-8">
            <Link to="/for-business">
              See how business teams use it
              <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
            </Link>
          </Button>
        </Section>

        {/* 12 — enterprise */}
        <Section muted>
          <SectionIntro
            eyebrow="Enterprise"
            title="Workforce, vendors and procurement in one standard."
          />
          <FeatureGrid items={enterprisePillars} />
          <Button asChild variant="ghost" className="mt-8">
            <Link to="/enterprise">
              Enterprise overview
              <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
            </Link>
          </Button>
        </Section>

        {/* 13 — trust */}
        <Section>
          <SectionIntro eyebrow="Trust" title="Protection that runs quietly in the background." />
          <FeatureGrid items={trustPillars} />
        </Section>

        {/* 14 — testimonials */}
        <Section muted>
          <SectionIntro eyebrow="Testimonials" title="What people say once the work is done." />
          <motion.ul
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true, amount: 0.2 }}
            variants={stagger(0.07)}
            className="mt-10 grid gap-4 lg:grid-cols-3"
          >
            {testimonials.map((item) => (
              <motion.li
                key={item.name}
                variants={fadeUp}
                className="rounded-2xl border border-border/70 bg-card p-6"
              >
                <Quote className="size-5 text-primary" aria-hidden />
                <p className="mt-4 text-sm leading-relaxed">{item.quote}</p>
                <p className="mt-6 text-sm font-semibold">{item.name}</p>
                <p className="text-sm text-muted-foreground">{item.role}</p>
              </motion.li>
            ))}
          </motion.ul>
        </Section>

        {/* 15 — case studies */}
        <Section>
          <div className="flex flex-wrap items-end justify-between gap-4">
            <SectionIntro eyebrow="Case studies" title="Evidence, not adjectives." />
            <Button asChild variant="ghost">
              <Link to="/case-studies">
                All case studies
                <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
              </Link>
            </Button>
          </div>
          <div className="mt-10 grid gap-4 lg:grid-cols-3">
            {caseStudies.map((study) => (
              <article key={study.slug} className="rounded-2xl border border-border/70 bg-card p-6">
                <Badge variant="secondary">{study.sector}</Badge>
                <h3 className="mt-4 text-base font-semibold tracking-[-0.02em]">{study.title}</h3>
                <p className="mt-3 text-sm text-muted-foreground">{study.problem}</p>
                <p className="mt-4 text-sm font-medium text-primary">{study.metric}</p>
              </article>
            ))}
          </div>
        </Section>

        <CTABanner />
      </main>
      <MarketingFooter />
    </div>
  );
}
