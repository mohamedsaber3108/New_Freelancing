import { createFileRoute, Link } from "@tanstack/react-router";
import { Check } from "lucide-react";
import { motion } from "motion/react";

import { CTABanner, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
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

const faqs = [
  { q: "When am I charged?", a: "Milestones are funded before work starts and released on acceptance. Platform fees apply to completed work only." },
  { q: "What if scope changes?", a: "A scope change is a documented amendment with its own price and acceptance criteria. Nothing changes silently." },
  { q: "Can I cancel mid-engagement?", a: "Yes, between milestones. Delivered work is settled through the resolution process." },
  { q: "Do freelancers pay to join?", a: "No. Providers keep a published share of each accepted milestone." },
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
                "flex flex-col rounded-2xl border p-7",
                plan.highlighted ? "border-primary/50 bg-card shadow-lg" : "border-border/70 bg-card",
              )}
            >
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-semibold">{plan.name}</h2>
                {plan.highlighted ? <Badge>Most chosen</Badge> : null}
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
