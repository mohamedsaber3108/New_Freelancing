import { createFileRoute, Link } from "@tanstack/react-router";
import { useState } from "react";
import { Bookmark, Check, MessageSquare, Sparkles, X } from "lucide-react";

import { meta } from "@/components/marketing/page-kit";
import { FirstUseHint } from "@/components/onboarding/first-use-hint";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Panel } from "@/design-system/primitives";
import { ProposalAssistant, SavedSearchesPanel } from "@/features/freelancer/growth";
import { ProviderInvitesPanel } from "@/features/freelancer/provider-invites";
import {
  AIPanel,
  Bullets,
  ConfirmAction,
  FreelancerShell,
  KeyValue,
  MetricBar,
  RiskBadge,
  Section,
  StatusPill,
  money,
} from "@/features/freelancer/kit";
import { useI18n } from "@/i18n/provider";
import { useFreelancerAgent, useOpportunityAction, useOpportunityFeed } from "@/hooks/use-freelancer";
import type { Opportunity } from "@/types/freelancer";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/freelancer/opportunities")({
  head: () =>
    meta(
      "Opportunities — USAM freelancer",
      "An AI-ranked opportunity feed with match reasoning, client risk, availability fit and one-click proposal drafting.",
    ),
  component: OpportunitiesPage,
});

const filters = ["All", "New", "Saved", "Accepted", "Ignored"] as const;

function OpportunitiesPage() {
  const tr = useTr();
  const feed = useOpportunityFeed();
  const action = useOpportunityAction();
  const [filter, setFilter] = useState<(typeof filters)[number]>("All");

  return (
    <FreelancerShell
      title={tr("Opportunities")}
      description={tr("Ranked for you — no bidding wars, no scrolling through noise.")}
      actions={
        <Button asChild size="sm" variant="outline">
          <Link to="/freelancer/matches">{tr("Matching settings")}</Link>
        </Button>
      }
    >
      <FirstUseHint
        id="freelancer-opportunities"
        title={tr("These are ranked, not listed")}
        body={tr("Every card explains why it matched you. Accept, save or ignore — the ranking learns from it.")}
      />

      <ProviderInvitesPanel />

      <SavedSearchesPanel />

      <div className="flex flex-wrap gap-2">
        {filters.map((item) => (
          <Button
            key={item}
            size="sm"
            variant={filter === item ? "default" : "outline"}
            onClick={() => setFilter(item)}
          >
            {tr(item)}
          </Button>
        ))}
      </div>

      <AsyncState
        query={feed}
        skeleton={<GridSkeleton count={3} />}
        isEmpty={(data) => data.results.length === 0}
      >
        {(data) => {
          const list = data.results.filter(
            (item) => filter === "All" || item.status === filter.toLowerCase(),
          );
          if (list.length === 0) {
            return (
              <Panel className="text-center text-sm text-muted-foreground">
                {tr("Nothing in")}{" “"}{filter}{"” "}{tr("yet. Try another view.")}
              </Panel>
            );
          }
          return (
            <div className="space-y-4">
              {list.map((opportunity) => (
                <OpportunityCard
                  key={opportunity.id}
                  opportunity={opportunity}
                  pending={action.isPending}
                  onAction={(kind) => action.mutate({ id: opportunity.id, action: kind })}
                />
              ))}
            </div>
          );
        }}
      </AsyncState>
    </FreelancerShell>
  );
}

/** Name and country, then only what is on record. A client with no history is "New client", not zero. */
function clientLine(client: Opportunity["client"], tr: (english: string) => string): string {
  const history = [
    client.hires ? `${client.hires} ${tr("hires")}` : "",
    client.rating ? `${client.rating}★` : "",
    client.verified ? tr("verified") : "",
  ].filter(Boolean);
  return [client.name, client.country, ...(history.length ? history : [tr("New client")])]
    .filter(Boolean)
    .join(" · ");
}

function OpportunityCard({
  opportunity,
  onAction,
  pending,
}: {
  opportunity: Opportunity;
  onAction: (kind: "accept" | "save" | "ignore") => void;
  pending: boolean;
}) {
  const { tr, formatDate } = useI18n();
  const agent = useFreelancerAgent();
  const [question, setQuestion] = useState("");

  return (
    <Panel className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0 space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-base font-semibold">{tr(opportunity.title)}</h3>
            <StatusPill status={opportunity.status} />
            <Badge variant="secondary">{tr(opportunity.engagementType)}</Badge>
          </div>
          <p className="text-sm text-muted-foreground">{opportunity.summary}</p>
        </div>
        <div className="text-end">
          <p className="text-2xl font-semibold text-primary">{opportunity.matchScore}%</p>
          <p className="text-xs text-muted-foreground">{tr("match")}</p>
        </div>
      </div>

      <KeyValue
        items={[
          {
            label: "Budget",
            value: opportunity.budget.text
              ? opportunity.budget.text
              : `${money(opportunity.budget.min, opportunity.budget.currency)} – ${money(opportunity.budget.max, opportunity.budget.currency)} · ${opportunity.budget.model}`,
          },
          { label: "Timeline", value: `${opportunity.timeline} · ${tr("starts")} ${opportunity.startsAt}` },
          {
            label: "Client",
            value: clientLine(opportunity.client, tr),
          },
          { label: "Posted", value: formatDate(opportunity.postedAt) },
        ]}
      />

      <div className="grid gap-4 md:grid-cols-3">
        <div className="space-y-2">
          <p className="text-xs uppercase tracking-[0.08em] text-muted-foreground">{tr("Why you matched")}</p>
          <Bullets items={opportunity.whyMatched.map((reason) => tr(reason))} />
        </div>
        {opportunity.clientRisk && opportunity.clientRiskReasons?.length ? (
          <div className="space-y-2">
            <div className="flex items-center gap-2">
              <p className="text-xs uppercase tracking-[0.08em] text-muted-foreground">{tr("Client risk")}</p>
              <RiskBadge risk={opportunity.clientRisk} />
            </div>
            <Bullets items={opportunity.clientRiskReasons} />
          </div>
        ) : null}
        <div className="space-y-2">
          <p className="text-xs uppercase tracking-[0.08em] text-muted-foreground">{tr("Similar past work")}</p>
          <Bullets items={opportunity.similarPastWork.map((item) => `${item.title} — ${item.outcome}`)} />
        </div>
      </div>

      <MetricBar
        label={tr("Availability fit")}
        value={opportunity.availabilityFit.fits ? 100 : 55}
        hint={`${opportunity.availabilityFit.hoursPerWeek}h/week · ${opportunity.availabilityFit.note}`}
      />

      <div className="flex flex-wrap gap-2">
        {opportunity.skills.map((skill) => (
          <Badge key={skill} variant="outline">
            {tr(skill)}
          </Badge>
        ))}
      </div>

      <div className="flex flex-wrap items-center gap-2 border-t border-border pt-4">
        <ConfirmAction
          trigger={
            <Button size="sm" disabled={pending}>
              <Check className="size-4" aria-hidden />
              {tr("Accept")}
            </Button>
          }
          title={tr("Accept this opportunity")}
          description={tr("Accepting signals commitment to the client and reserves capacity in your calendar.")}
          details={[
            { label: "Opportunity", value: opportunity.title },
            { label: "Client", value: opportunity.client.name },
            {
              label: "Budget",
              value: `${money(opportunity.budget.min)} – ${money(opportunity.budget.max)}`,
            },
            { label: "Capacity", value: `${opportunity.availabilityFit.hoursPerWeek}h per week` },
          ]}
          acknowledgement={tr("I understand accepting reserves my capacity and is visible to the client.")}
          confirmLabel={tr("Accept opportunity")}
          pending={pending}
          onConfirm={() => onAction("accept")}
        />
        <Button size="sm" variant="outline" disabled={pending} onClick={() => onAction("save")}>
          <Bookmark className="size-4" aria-hidden />
          {tr("Save")}
        </Button>
        <Button size="sm" variant="ghost" disabled={pending} onClick={() => onAction("ignore")}>
          <X className="size-4" aria-hidden />
          {tr("Ignore")}
        </Button>
      </div>

      <ProposalAssistant opportunity={opportunity} />

      <AIPanel title={tr("Ask AI about this opportunity")}>
        <form
          className="flex flex-wrap gap-2"
          onSubmit={(event) => {
            event.preventDefault();
            if (question.trim().length < 3) return;
            agent.mutate({ prompt: `${opportunity.title}: ${question}` });
          }}
        >
          <label className="sr-only" htmlFor={`ask-${opportunity.id}`}>
            {tr("Ask about")}{" "}{tr(opportunity.title)}
          </label>
          <Input
            id={`ask-${opportunity.id}`}
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder={tr("Is this priced fairly for my level?")}
            className="min-w-[16rem] flex-1"
          />
          <Button type="submit" size="sm" variant="outline" disabled={agent.isPending}>
            <MessageSquare className="size-4" aria-hidden />
            {agent.isPending ? tr("Thinking…") : tr("Ask")}
          </Button>
        </form>
        {agent.isError ? (
          <p className="text-sm text-error">
            {tr("The assistant could not answer.")}{" "}
            <Button type="button" variant="link" className="h-auto p-0 align-baseline text-inherit underline" onClick={() => agent.reset()}>
              {tr("Try again")}
            </Button>
          </p>
        ) : null}
        {agent.data ? <p className="text-sm text-muted-foreground">{agent.data.content}</p> : null}
      </AIPanel>
    </Panel>
  );
}
