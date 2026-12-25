import { createFileRoute, Link } from "@tanstack/react-router";
import { Check } from "lucide-react";

import { CTABanner, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { Button } from "@/components/ui/button";
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import { faqPageJsonLd } from "@/components/seo/json-ld";
import { pricingPlans } from "@/features/marketing/content";
import { pricingFaqs } from "@/features/marketing/pricing-faqs";
import { PublicShell } from "@/layouts/public-shell";
import { cn } from "@/lib/utils";
import { Reveal } from "@/components/motion/reveal";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/pricing")({
  head: () =>
    meta(
      "Pricing — fees shown on the quote before you fund",
      "Free to browse and scope. The quote shows the platform fee and taxes before you fund. Business and enterprise terms on request.",
      { path: "/pricing", jsonLd: faqPageJsonLd(pricingFaqs) ?? [] },
    ),
  component: PricingPage,
});

function PricingPage() {
  const tr = useTr();
  return (
    <PublicShell>
      <PageHero
        eyebrow={tr("Pricing")}
        title={tr("Know the fee before you fund.")}
        body={tr("No charge for browsing, matching or scoping. The quote shows the platform fee and taxes before you pay.")}
      />
      <Section>
        <Reveal className="grid gap-4 lg:grid-cols-3">
          {pricingPlans.map((plan) => (
            <div
              key={plan.name}
              className={cn(
                "flex flex-col rounded-lg border p-7",
                plan.highlighted ? "border-primary/50 bg-card shadow-lg" : "border-border bg-card",
              )}
            >
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-semibold">{tr(plan.name)}</h2>
              </div>
              <p className="mt-4 text-3xl font-semibold tracking-[-0.03em]">{tr(plan.price)}</p>
              <p className="text-sm text-muted-foreground">{tr(plan.period)}</p>
              <p className="mt-4 text-sm text-muted-foreground">{tr(plan.body)}</p>
              <ul className="mt-6 flex-1 space-y-3">
                {plan.features.map((feature) => (
                  <li key={feature} className="flex gap-2 text-sm">
                    <Check className="mt-0.5 size-4 shrink-0 text-primary" aria-hidden />
                    {tr(feature)}
                  </li>
                ))}
              </ul>
              <Button asChild className="mt-7" variant={plan.highlighted ? "default" : "outline"}>
                <Link to={plan.name === "Individual" ? "/explore" : "/contact"}>{tr(plan.cta)}</Link>
              </Button>
            </div>
          ))}
        </Reveal>
      </Section>
      <Section muted>
        <SectionIntro title={tr("Questions people ask before signing")} />
        <Accordion type="single" collapsible className="mt-8 max-w-3xl">
          {pricingFaqs.map((faq) => (
            <AccordionItem key={faq.q} value={faq.q}>
              <AccordionTrigger>{tr(faq.q)}</AccordionTrigger>
              <AccordionContent className="text-muted-foreground">{tr(faq.a)}</AccordionContent>
            </AccordionItem>
          ))}
        </Accordion>
      </Section>
      <CTABanner />
    </PublicShell>
  );
}
