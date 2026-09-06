import { createFileRoute } from "@tanstack/react-router";
import { motion } from "motion/react";
import { ArrowRight, ShieldCheck, Sparkles } from "lucide-react";

import { fadeUp, stagger } from "@/animations/presets";
import { useMotionVariants } from "@/animations/use-reduced-motion";
import { AIChatBubble, AIComposer, AISuggestionList, AIThinkingState } from "@/components/ai/ai-components";
import {
  AnimatedGrid,
  ServiceCard,
  SolutionCard,
  TalentCard,
  TeamCard,
} from "@/components/marketplace/cards";
import { AsyncState, GridSkeleton, InlineLoading } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import { Panel, SectionHeading, Stepper } from "@/design-system/primitives";
import {
  useAIMessages,
  useAIReply,
  useAISuggestions,
  useServices,
  useSolutions,
  useTalent,
  useTeams,
} from "@/hooks/use-platform-data";
import { useI18n } from "@/i18n/provider";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "Ovria — AI talent, services and verified outcomes" },
      {
        name: "description",
        content:
          "Describe a problem and Ovria scopes it, prices it, routes it to the right freelancer, expert, team or agency, then monitors delivery until the outcome is verified.",
      },
      { property: "og:title", content: "Ovria — AI talent, services and verified outcomes" },
      {
        property: "og:description",
        content:
          "Problem-first hiring: AI discovery, scoping, pricing, delivery monitoring and verified outcomes.",
      },
    ],
  }),
  component: Home,
});

const journey = [
  "Problem",
  "AI discovery",
  "Solution router",
  "Scope & price",
  "Provider",
  "Contract",
  "Execution",
  "QA",
  "Acceptance",
  "Proof of work",
];

function Home() {
  const { t } = useI18n();
  const talent = useTalent();
  const services = useServices();
  const solutions = useSolutions();
  const teams = useTeams();
  const suggestions = useAISuggestions();
  const messages = useAIMessages();
  const reply = useAIReply();
  const container = useMotionVariants(stagger(0.08));
  const item = useMotionVariants(fadeUp);

  return (
    <PublicShell>
      <section className="relative overflow-hidden border-b border-border/70 bg-grid-noise">
        <div className="mx-auto grid w-full max-w-7xl gap-10 px-4 py-20 sm:px-6 lg:grid-cols-[1.1fr_1fr] lg:py-28">
          <motion.div initial="hidden" animate="visible" variants={container} className="space-y-6">
            <motion.p
              variants={item}
              className="inline-flex items-center gap-2 rounded-full border border-primary/25 bg-primary/8 px-3 py-1 text-xs font-medium text-primary"
            >
              <Sparkles className="size-3.5" aria-hidden />
              {t("hero.eyebrow")}
            </motion.p>
            <motion.h1
              variants={item}
              className="max-w-2xl text-4xl font-semibold leading-[1.05] tracking-[-0.03em] sm:text-6xl"
            >
              {t("hero.title")}
            </motion.h1>
            <motion.p variants={item} className="max-w-xl text-base text-muted-foreground sm:text-lg">
              {t("hero.subtitle")}
            </motion.p>
            <motion.div variants={item} className="flex flex-wrap gap-3">
              <Button size="lg">
                {t("hero.cta")}
                <ArrowRight className="size-4 rtl:-scale-x-100" aria-hidden />
              </Button>
              <Button size="lg" variant="outline">
                {t("hero.secondary")}
              </Button>
            </motion.div>
            <motion.p
              variants={item}
              className="inline-flex items-center gap-2 text-xs text-muted-foreground"
            >
              <ShieldCheck className="size-4 text-success" aria-hidden />
              Escrow-funded milestones, AI monitoring and verified proof of work.
            </motion.p>
          </motion.div>

          <motion.div initial="hidden" animate="visible" variants={item}>
            <Panel variant="glass" padding="lg" className="space-y-4">
              <SectionHeading eyebrow="AI discovery" title="Describe the problem" />
              <div className="space-y-3">
                <AsyncState query={messages} skeleton={<InlineLoading />}>
                  {(data) => (
                    <div className="space-y-3">
                      {data.results.slice(-3).map((message) => (
                        <AIChatBubble key={message.id} message={message} />
                      ))}
                    </div>
                  )}
                </AsyncState>
                {reply.isPending ? <AIThinkingState /> : null}
              </div>
              <AIComposer onSubmit={(value) => reply.mutate(value)} isPending={reply.isPending} />
            </Panel>
          </motion.div>
        </div>
      </section>

      <section className="mx-auto w-full max-w-7xl space-y-6 px-4 py-16 sm:px-6">
        <SectionHeading
          eyebrow="Journey"
          title={t("journey.title")}
          description="Every engagement follows the same verified path, whatever the provider type."
        />
        <Panel padding="lg">
          <Stepper steps={journey} current={3} />
        </Panel>
      </section>

      <section id="talent" className="mx-auto w-full max-w-7xl space-y-6 px-4 pb-16 sm:px-6">
        <SectionHeading
          eyebrow="Talent"
          title="Matched providers, explained"
          description="Freelancers, specialists, experts, consultants, squads, agencies and vendors."
        />
        <AsyncState
          query={talent}
          skeleton={<GridSkeleton count={3} />}
          isEmpty={(d) => d.results.length === 0}
        >
          {(d) => (
            <AnimatedGrid columns={3}>
              {d.results.slice(0, 3).map((provider) => (
                <TalentCard key={provider.id} provider={provider} />
              ))}
            </AnimatedGrid>
          )}
        </AsyncState>
      </section>

      <section id="services" className="mx-auto w-full max-w-7xl space-y-6 px-4 pb-16 sm:px-6">
        <SectionHeading eyebrow="Services" title="Productised, scoped and priced" />
        <AsyncState
          query={services}
          skeleton={<GridSkeleton count={3} />}
          isEmpty={(d) => d.results.length === 0}
        >
          {(d) => (
            <AnimatedGrid columns={3}>
              {d.results.slice(0, 3).map((service) => (
                <ServiceCard key={service.id} service={service} />
              ))}
            </AnimatedGrid>
          )}
        </AsyncState>
      </section>

      <section id="solutions" className="mx-auto w-full max-w-7xl space-y-6 px-4 pb-16 sm:px-6">
        <SectionHeading eyebrow="Solutions" title="Managed outcomes, end to end" />
        <AsyncState
          query={solutions}
          skeleton={<GridSkeleton count={2} />}
          isEmpty={(d) => d.results.length === 0}
        >
          {(d) => (
            <AnimatedGrid columns={2}>
              {d.results.slice(0, 2).map((solution) => (
                <SolutionCard key={solution.id} solution={solution} />
              ))}
            </AnimatedGrid>
          )}
        </AsyncState>
      </section>

      <section className="mx-auto w-full max-w-7xl space-y-6 px-4 pb-16 sm:px-6">
        <SectionHeading eyebrow="Teams" title="Assembled squads with real capacity" />
        <AsyncState
          query={teams}
          skeleton={<GridSkeleton count={2} />}
          isEmpty={(d) => d.results.length === 0}
        >
          {(d) => (
            <AnimatedGrid columns={2}>
              {d.results.slice(0, 2).map((team) => (
                <TeamCard key={team.id} team={team} />
              ))}
            </AnimatedGrid>
          )}
        </AsyncState>
      </section>

      <section id="outcomes" className="mx-auto w-full max-w-7xl space-y-6 px-4 pb-24 sm:px-6">
        <SectionHeading
          eyebrow="AI monitoring"
          title="The system intervenes before delivery slips"
          description="Recommendations, actions and automations — with human approval where it matters."
        />
        <AsyncState
          query={suggestions}
          skeleton={<AIThinkingState />}
          isEmpty={(d) => d.results.length === 0}
        >
          {(d) => <AISuggestionList suggestions={d.results.slice(0, 4)} />}
        </AsyncState>
      </section>
    </PublicShell>
  );
}
