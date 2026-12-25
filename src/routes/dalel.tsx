import { MoneyAmount } from "@/design-system/money-amount";
import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";

import { ArrowRight, Check, CornerDownLeft, Loader2, RotateCcw } from "lucide-react";
import { useState } from "react";


import { DalelMark } from "@/components/brand/dalel-mark";
import { Container, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { AiUseNotice } from "@/components/legal/point-of-action-notices";
import { useAnalyzeBrief, useRoutingOptions } from "@/hooks/use-platform-data";
import { useI18n } from "@/i18n/provider";
import { PublicShell } from "@/layouts/public-shell";
import { useEngagementStore } from "@/stores/engagement-store";
import { briefConfidenceLabel, budgetText, confidenceLabel, type ExtractedBrief } from "@/types/engagement";

export const Route = createFileRoute("/dalel")({
  head: () =>
    meta(
      "Dalel — your intelligent guide to getting work done",
      "Describe what you are trying to achieve. Dalel understands the goal, asks what matters, and shows the right way to deliver it — with cost, timeline and reasoning.",
      { path: "/dalel" },
    ),
  component: DalelPage,
});

const EXAMPLES = [
  "I need a mobile app for my startup.",
  "I need someone to redesign my website.",
  "I want to build a marketing team.",
  "I need help validating my business idea.",
  "I need to automate our customer support.",
];

const CAPABILITIES = [
  { title: "Understands the goal", body: "Reads plain language, a pasted brief, a link or a voice note." },
  { title: "Asks only what matters", body: "A few clarifying questions instead of a twenty-field form." },
  { title: "Names the trade-offs", body: "Speed, cost and ownership, made explicit before you commit." },
  { title: "Explains every recommendation", body: "Why this shape, this budget band, this timeline." },
  { title: "Writes the brief for you", body: "Scope, deliverables and acceptance criteria you can edit." },
  { title: "Hands you into the flow", body: "Straight into matching, proposal, contract and funding." },
];

function DalelPage() {
  const { tr, formatNumber } = useI18n();
  const navigate = useNavigate();
  const [value, setValue] = useState("");
  const [asked, setAsked] = useState("");
  const [brief, setLocalBrief] = useState<ExtractedBrief | null>(null);
  const analyze = useAnalyzeBrief();
  const routing = useRoutingOptions(brief);
  const setSeed = useEngagementStore((s) => s.setSeed);

  const ask = (text: string) => {
    const clean = text.trim();
    if (!clean || analyze.isPending) return;
    setAsked(clean);
    setValue("");
    analyze.mutate({ text: clean, attachments: 0 }, { onSuccess: (r) => setLocalBrief(r.brief) });
  };

  const handoff = () => {
    setSeed(asked);
    void navigate({ to: "/discover" });
  };

  const reset = () => {
    setAsked("");
    setLocalBrief(null);
    analyze.reset();
  };

  return (
    <PublicShell>
      {/* Hero */}
      <section className="relative overflow-hidden border-b border-border bg-surface">
        <div className="pointer-events-none absolute inset-0 bg-blueprint" aria-hidden />
        <Container className="relative py-16 sm:py-24">
          <div className="max-w-3xl animate-fade-in">
            <div className="inline-flex items-center gap-2 rounded-full border border-border bg-background px-3 py-1.5 text-xs font-medium">
              <DalelMark className="size-4 text-primary" tone="brand" />
              {tr("Dalel")}
            </div>
            <h1
              className="mt-6 text-balance text-4xl font-semibold tracking-[-0.035em] sm:text-5xl lg:text-[3.5rem] lg:leading-[1.03]"
            >
              {tr("Meet Dalel.")}
            </h1>
            <p className="mt-5 max-w-2xl text-lg leading-relaxed text-muted-foreground">
              {tr("Your intelligent guide to finding the right way to get work done. Tell it the goal — it does the routing.")}
            </p>

            <div className="mt-9">
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  ask(value);
                }}
                className="rounded-lg border border-border bg-background p-3 shadow-soft"
              >
                <label htmlFor="dalel-input" className="sr-only">
                  {tr("What are you trying to achieve?")}
                </label>
                <Textarea
                  id="dalel-input"
                  rows={3}
                  value={value}
                  onChange={(e) => setValue(e.target.value)}
                  placeholder={tr("What are you trying to achieve?")}
                  className="resize-none border-0 bg-transparent px-1 text-base shadow-none focus-visible:ring-0"
                />
                <div className="flex flex-wrap items-center justify-between gap-3 px-1 pt-2">
                  <p className="text-xs text-muted-foreground">
                    {tr("Nothing is committed. You approve every step.")}
                  </p>
                  <Button type="submit" disabled={!value.trim() || analyze.isPending}>
                    {analyze.isPending ? tr("Thinking…") : tr("Ask Dalel")}
                    <CornerDownLeft className="size-4 rtl:-scale-x-100" aria-hidden />
                  </Button>
                </div>
              </form>

              <ul className="mt-4 flex flex-wrap gap-2">
                {EXAMPLES.map((example) => (
                  <li key={example}>
                    <Button variant="outline" size="sm" onClick={() => ask(tr(example))}>
                      {tr(example)}
                    </Button>
                  </li>
                ))}
              </ul>

              <AiUseNotice className="mt-4 max-w-xl" />
            </div>
          </div>
        </Container>
      </section>

      {/* Live guidance */}
      {asked ? (
        <Section id="dalel-answer">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="max-w-2xl">
              <p className="text-xs font-medium uppercase tracking-[0.18em] text-primary">{tr("You said")}</p>
              <p className="mt-3 text-2xl font-semibold tracking-[-0.02em]">{asked}</p>
            </div>
            <Button variant="ghost" size="sm" onClick={reset}>
              <RotateCcw className="size-4" aria-hidden />
              {tr("Start over")}
            </Button>
          </div>

          {analyze.isPending ? (
            <Card className="mt-10 flex items-center gap-3 rounded-lg border-border px-5 py-4 text-sm text-muted-foreground shadow-none">
              <Loader2 className="size-4 animate-spin text-primary" aria-hidden />
              {tr("Understanding → structuring → recommending")}
            </Card>
          ) : null}

          {analyze.isError ? (
            <Card className="mt-10 rounded-lg border-border p-6 shadow-none">
              <p className="text-sm font-semibold">{tr("Dalel could not read that just now.")}</p>
              <p className="mt-2 text-sm text-muted-foreground">
                {tr("It happens. Try again, or continue into discovery and describe it there.")}
              </p>
              <div className="mt-4 flex gap-2">
                <Button size="sm" onClick={() => ask(asked)}>
                  {tr("Try again")}
                </Button>
                <Button size="sm" variant="outline" onClick={handoff}>
                  {tr("Continue in discovery")}
                </Button>
              </div>
            </Card>
          ) : null}

          {brief ? (
            <div className="mt-10 grid gap-8 lg:grid-cols-[0.9fr_1.1fr]">
              {/* what Dalel understood */}
              <Card className="rounded-lg border-border p-6 shadow-none">
                <div className="flex items-center justify-between gap-3">
                  <h3 className="text-sm font-semibold uppercase tracking-[0.12em]">
                    {tr("What Dalel understood")}
                  </h3>
                  <Badge variant="secondary">{tr("AI confidence")}: {tr(briefConfidenceLabel(brief.confidence))}</Badge>
                </div>
                <dl className="mt-5 space-y-4 text-sm">
                  {[
                    ["Goal", brief.goal],
                    ["Scope", brief.scope],
                    ["Industry", brief.industry],
                    ["Timeline", brief.timeline],
                    [
                      "Budget band",
                      brief.budgetKnown === false || brief.budgetMax <= 0
                        ? tr("Not specified yet")
                        : budgetText(brief, (n) => formatNumber(Math.round(n)), tr),
                    ],
                    ["Expected outcome", brief.expectedOutcome],
                  ].map(([label, text]) => (
                    <div key={label} className="grid grid-cols-[8rem_1fr] gap-3">
                      <dt className="text-muted-foreground">{tr(label)}</dt>
                      <dd className="font-medium">
                        <bdi>{text}</bdi>
                      </dd>
                    </div>
                  ))}
                </dl>
                {brief.clarifications.length ? (
                  <div className="mt-6 border-t border-border pt-5">
                    <p className="text-sm font-medium">{tr("Dalel still wants to know")}</p>
                    <ul className="mt-3 space-y-2 text-sm text-muted-foreground">
                      {brief.clarifications.map((q) => (
                        <li key={q} className="flex gap-2">
                          <span className="mt-2 size-1.5 shrink-0 rounded-full bg-primary" aria-hidden />
                          {q}
                        </li>
                      ))}
                    </ul>
                  </div>
                ) : null}
                <Button className="mt-6 w-full" onClick={handoff}>
                  {tr("Answer these in discovery")}
                  <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
                </Button>
              </Card>

              {/* how it could be delivered */}
              <div>
                <h3 className="text-sm font-semibold uppercase tracking-[0.12em]">
                  {tr("Ways Dalel would deliver this")}
                </h3>
                {routing.isPending ? (
                  <p className="mt-5 text-sm text-muted-foreground">{tr("Weighing the options…")}</p>
                ) : null}
                <ul className="mt-5 space-y-3">
                  {(routing.data?.results ?? []).map((option) => (
                    <li
                      key={option.id}
                      className="rounded-lg border border-border bg-card p-5 transition-colors hover:border-primary/40"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <p className="font-semibold">{tr(option.title)}</p>
                        <div className="flex items-center gap-2">
                          {option.recommended ? <Badge>{tr("Recommended")}</Badge> : null}
                          <span className="text-xs text-muted-foreground">{tr("Estimated confidence")}: {tr(confidenceLabel(option))}
                          </span>
                        </div>
                      </div>
                      <p className="mt-2 text-sm text-muted-foreground">{option.summary}</p>
                      <ul className="mt-4 space-y-1.5 text-sm">
                        {option.why.slice(0, 2).map((reason) => (
                          <li key={reason} className="flex gap-2 text-muted-foreground">
                            <Check className="mt-0.5 size-4 shrink-0 text-primary" aria-hidden />
                            {tr(reason)}
                          </li>
                        ))}
                      </ul>
                      {option.estimatedCost && option.priceBand ? (
                        <p className="mt-4 text-sm font-medium tabular-nums">
                          <bdi>
                            <MoneyAmount amount={option.estimatedCost[0]} currency={option.priceBand.currency} maximumFractionDigits={0} /> –{" "}
                            <MoneyAmount amount={option.estimatedCost[1]} currency={option.priceBand.currency} maximumFractionDigits={0} />
                            {option.estimatedWeeks
                              ? ` · ${option.estimatedWeeks[0]}–${option.estimatedWeeks[1]} `
                              : null}
                            {option.estimatedWeeks ? tr("weeks") : null}
                          </bdi>
                        </p>
                      ) : (
                        <p className="mt-4 text-sm text-muted-foreground">
                          {tr("Not enough priced work on USAM yet to show a range for this path. You get real prices from providers in the next steps.")}
                        </p>
                      )}
                    </li>
                  ))}
                </ul>
                <Button variant="outline" className="mt-5" onClick={handoff}>
                  {tr("Continue with this plan")}
                  <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
                </Button>
              </div>
            </div>
          ) : null}
        </Section>
      ) : null}

      {/* What Dalel does */}
      <Section muted>
        <SectionIntro
          eyebrow={tr("How it guides")}
          title={tr("A consultant, not a chatbot.")}
          body={tr("Dalel is built around one job: turning a sentence into a plan you can fund.")}
        />
        <div className="mt-10 grid gap-px overflow-hidden rounded-lg border border-border bg-border sm:grid-cols-2 lg:grid-cols-3">
          {CAPABILITIES.map((item) => (
            <div key={item.title} className="bg-card p-6">
              <h3 className="text-sm font-semibold">{tr(item.title)}</h3>
              <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{tr(item.body)}</p>
            </div>
          ))}
        </div>
      </Section>

      {/* Handoff */}
      <Section>
        <Card className="grid items-center gap-8 rounded-lg border-border p-8 shadow-none lg:grid-cols-[1.2fr_0.8fr] lg:p-12">
          <div>
            <h2 className="text-balance text-3xl font-semibold tracking-[-0.03em]">
              {tr("Dalel stays with you after the plan.")}
            </h2>
            <p className="mt-4 max-w-xl text-muted-foreground">
              {tr("It explains why a person matches, whether a price is reasonable, what should happen next on a project, and what is at risk before it costs you.")}
            </p>
            <div className="mt-7 flex flex-wrap gap-3">
              <Button asChild size="lg">
                <Link to="/discover">{tr("Start with a problem")}</Link>
              </Button>
              <Button asChild size="lg" variant="outline">
                <Link to="/explore">{tr("Explore instead")}</Link>
              </Button>
            </div>
          </div>
          <DalelMark className="mx-auto size-40 text-primary" tone="brand" />
        </Card>
      </Section>
    </PublicShell>
  );
}
