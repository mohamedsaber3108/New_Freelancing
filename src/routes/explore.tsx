import { createFileRoute } from "@tanstack/react-router";
import { motion } from "motion/react";
import { ArrowRight, LayoutGrid, Sparkles } from "lucide-react";
import { useState } from "react";

import { AIComposer } from "@/components/ai/ai-components";
import { CatalogSection } from "@/components/marketing/catalog-section";
import { CTABanner, Section, SectionIntro, PageHero, meta } from "@/components/marketing/page-kit";
import { ServiceCard, SolutionCard, TalentCard, TeamCard } from "@/components/marketplace/cards";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { discoverySteps, solveWays } from "@/features/marketing/content";
import { useServices, useSolutions, useTalent, useTeams } from "@/hooks/use-platform-data";
import { useI18n } from "@/i18n/provider";
import { PublicShell } from "@/layouts/public-shell";
import { fadeUp, stagger } from "@/animations/presets";

export const Route = createFileRoute("/explore")({
  head: () =>
    meta(
      "Explore — describe a problem, see every way to solve it",
      "Start from the problem. Compare talent, packaged services, outcome solutions and assembled teams in one place.",
    ),
  component: ExplorePage,
});

function ExplorePage() {
  const { tr } = useI18n();
  const [problem, setProblem] = useState("");
  const talent = useTalent();
  const services = useServices();
  const solutions = useSolutions();
  const teams = useTeams();

  return (
    <PublicShell>
      <PageHero
        eyebrow={tr("AI discovery")}
        title={tr("Describe what you need to get done.")}
        body={tr(
          "No job post, no spec. Tell us the problem and the platform routes it to the delivery shape that fits — an expert, a service, a squad or a managed outcome.",
        )}
      >
        <div className="mt-10 max-w-3xl">
          <AIComposer key={problem} onSubmit={(value) => setProblem(value)} />
          <motion.ul
            initial="hidden"
            animate="visible"
            variants={stagger(0.05)}
            className="mt-4 flex flex-wrap gap-2"
          >
            {[
              "I need to launch an ecommerce store",
              "Our support queue is out of control",
              "We need an MVP in eight weeks",
              "Activation is stuck at 19%",
            ].map((example) => (
              <motion.li key={example} variants={fadeUp}>
                <Button variant="outline" size="sm" onClick={() => setProblem(example)}>
                  <Sparkles className="size-3.5" aria-hidden />
                  {example}
                </Button>
              </motion.li>
            ))}
          </motion.ul>
        </div>
      </PageHero>

      <Section muted>
        <SectionIntro
          eyebrow="Routing"
          title="One problem. Multiple ways to solve it."
          body="Discovery does not force you down a single path. It shows the trade-offs between speed, cost and ownership."
        />
        <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {solveWays.map((way) => (
            <div key={way.id} className="rounded-lg border border-border bg-card p-5">
              <way.icon className="size-5 text-primary" aria-hidden />
              <h3 className="mt-4 text-sm font-semibold">{way.title}</h3>
              <p className="mt-2 text-sm text-muted-foreground">{way.body}</p>
            </div>
          ))}
        </div>
      </Section>

      <Section>
        <SectionIntro
          eyebrow="Example"
          title="From a sentence to a funded plan"
          body="“I need to launch an ecommerce store.” Here is what discovery does with it."
        />
        <ol className="mt-10 grid gap-3 lg:grid-cols-6">
          {discoverySteps.map((step, i) => (
            <li key={step.id} className="rounded-lg border border-border bg-card p-5">
              <span className="text-xs uppercase tracking-[0.14em] text-primary">
                {String(i + 1).padStart(2, "0")}
              </span>
              <p className="mt-2 text-sm font-semibold">{step.label}</p>
              <p className="mt-2 text-sm text-muted-foreground">{step.body}</p>
            </li>
          ))}
        </ol>
      </Section>

      <Section muted>
        <SectionIntro eyebrow="Browse" title="Everything available right now" />
        <Tabs defaultValue="talent" className="mt-8">
          <TabsList>
            <TabsTrigger value="talent">Talent</TabsTrigger>
            <TabsTrigger value="services">Services</TabsTrigger>
            <TabsTrigger value="solutions">Solutions</TabsTrigger>
            <TabsTrigger value="teams">Teams</TabsTrigger>
          </TabsList>
          <TabsContent value="talent" className="mt-6">
            <CatalogSection
              query={talent}
              keyOf={(p) => p.id}
              render={(p) => <TalentCard provider={p} />}
            />
          </TabsContent>
          <TabsContent value="services" className="mt-6">
            <CatalogSection
              query={services}
              keyOf={(s) => s.id}
              render={(s) => <ServiceCard service={s} />}
            />
          </TabsContent>
          <TabsContent value="solutions" className="mt-6">
            <CatalogSection
              query={solutions}
              keyOf={(s) => s.id}
              render={(s) => <SolutionCard solution={s} />}
            />
          </TabsContent>
          <TabsContent value="teams" className="mt-6">
            <CatalogSection query={teams} keyOf={(t) => t.id} render={(t) => <TeamCard team={t} />} />
          </TabsContent>
        </Tabs>
        <div className="mt-8 flex flex-wrap gap-3">
          <Button asChild variant="ghost">
            <a href="/categories">
              {tr("Browse by category")}
              <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
            </a>
          </Button>
          <Button asChild variant="ghost">
            <a href="/features">
              <LayoutGrid className="size-4" aria-hidden />
              {tr("See all features")}
            </a>
          </Button>
        </div>
      </Section>

      <CTABanner />
    </PublicShell>
  );
}
