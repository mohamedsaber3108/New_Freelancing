import { createFileRoute, Link } from "@tanstack/react-router";
import { Check } from "lucide-react";
import { motion } from "motion/react";

import { CTABanner, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { Button } from "@/components/ui/button";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";
import { pricingPlans } from "@/features/marketing/content";
import { fadeUp, stagger } from "@/animations/presets";
import { PublicShell } from "@/layouts/public-shell";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/pricing")({
  head: () =>
    meta(
      "Pricing — you pay for outcomes, not for access",
      "Free to start, a business plan for teams running several engagements, and negotiated enterprise terms.",
    ),
  component: PricingPage,
});

// Answers repeat what the contract and checkout already say. No fee numbers here: the quote
// shows the fee and taxes before anyone funds a project.
const faqs = [
  {
    q: "When am I charged?",
    a: "You fund the project before work starts. The money is held, and released milestone by milestone after you accept the work.",
  },
  {
    q: "What if scope changes?",
    a: "Scope changes are written down as a change order. Nothing changes silently.",
  },
  {
    q: "Can I cancel mid-engagement?",
    a: "Either side may cancel with 7 days notice. Funds that were not spent are refunded. The contract you sign has the exact terms.",
  },
  {
    q: "What fees will I see?",
    a: "The quote shows the platform fee and any taxes before you fund. Nothing is charged before you fund.",
  },
];

function PricingPage() {
  return (
    <PublicShell>
      <PageHero
        eyebrow="Pricing"
        title="Priced around delivered outcomes."
        body="No charge for browsing, matching or scoping. Fees apply when work is accepted."
      />
      <Section>
        <motion.div
          initial="hidden"
          whileInView="visible"
          viewport={{ once: true, amount: 0.2 }}
          variants={stagger(0.08)}
          className="grid gap-4 lg:grid-cols-3"
        >
          {pricingPlans.map((plan) => (
            <motion.div
              key={plan.name}
              variants={fadeUp}
              className={cn(
                "flex flex-col rounded-lg border p-7",
                plan.highlighted ? "border-primary/50 bg-card shadow-lg" : "border-border bg-card",
              )}
            >
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-semibold">{plan.name}</h2>
              </div>
              <p className="mt-4 text-3xl font-semibold tracking-[-0.03em]">{plan.price}</p>
              <p className="text-sm text-muted-foreground">{plan.period}</p>
              <p className="mt-4 text-sm text-muted-foreground">{plan.body}</p>
              <ul className="mt-6 flex-1 space-y-3">
                {plan.features.map((feature) => (
                  <li key={feature} className="flex gap-2 text-sm">
                    <Check className="mt-0.5 size-4 shrink-0 text-primary" aria-hidden />
                    {feature}
                  </li>
                ))}
              </ul>
              <Button asChild className="mt-7" variant={plan.highlighted ? "default" : "outline"}>
                <Link to={plan.name === "Enterprise" ? "/contact" : "/explore"}>{plan.cta}</Link>
              </Button>
            </motion.div>
          ))}
        </motion.div>
      </Section>
      <Section muted>
        <SectionIntro title="Questions people ask before signing" />
        <Accordion type="single" collapsible className="mt-8 max-w-3xl">
          {faqs.map((faq) => (
            <AccordionItem key={faq.q} value={faq.q}>
              <AccordionTrigger>{faq.q}</AccordionTrigger>
              <AccordionContent className="text-muted-foreground">{faq.a}</AccordionContent>
            </AccordionItem>
          ))}
        </Accordion>
      </Section>
      <CTABanner />
    </PublicShell>
  );
}
