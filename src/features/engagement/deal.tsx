/** AI proposal drafting, dynamic quoting and negotiation. */
import { MoneyAmount } from "@/design-system/money-amount";
import { useNavigate } from "@tanstack/react-router";
import { ArrowRight, Clock, FileSignature, Sparkles } from "lucide-react";
import { useState } from "react";

import { CardSkeleton, ErrorState } from "@/components/states/state-views";
import { Panel, SectionHeading, Text } from "@/design-system/primitives";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Slider } from "@/components/ui/slider";
import { Switch } from "@/components/ui/switch";
import { Textarea } from "@/components/ui/textarea";
import { useCreateContract, useCreateQuote, useProposalDraft } from "@/hooks/use-platform-data";
import { useRequireLogin } from "@/hooks/use-require-login";
import { useEngagementStore } from "@/stores/engagement-store";
import type { NegotiationEntry } from "@/types/engagement";

import { Bullets, ConfirmAction, KeyValue, StepGate, money } from "./journey-kit";
import { useTr } from "@/i18n/provider";

const ADDONS = [
  { id: "addon_analytics", label: "Analytics instrumentation", detail: "Event tracking and dashboards", amount: 1200 },
  { id: "addon_training", label: "Team enablement", detail: "Two handover workshops", amount: 800 },
  { id: "addon_support", label: "30-day post-launch support", detail: "Bug fixes and tuning", amount: 1500 },
];

export function ProposalAndQuote() {
  const tr = useTr();
  const navigate = useNavigate();
  const {
    brief,
    blueprint,
    shortlist,
    selectedCandidateId,
    proposal,
    setProposal,
    quote,
    setQuote,
  } = useEngagementStore();
  const candidate = shortlist.find((c) => c.id === selectedCandidateId) ?? shortlist[0] ?? null;

  const [addons, setAddons] = useState<string[]>([]);
  const [complexity, setComplexity] = useState(10);
  const [rush, setRush] = useState(false);
  const [teamSize, setTeamSize] = useState(blueprint?.teamSize ?? 2);
  const [taxable, setTaxable] = useState(false);
  const [ask, setAsk] = useState("");

  const draft = useProposalDraft(candidate, brief, blueprint);
  const createQuote = useCreateQuote();

  if (!brief || !blueprint)
    return (
      <StepGate
        title={tr("Design the solution first")}
        body={tr("A proposal needs an approved scope, timeline and budget range to draft against.")}
        to="/discover"
        cta={tr("Back to discovery")}
      />
    );
  if (!candidate)
    return (
      <StepGate
        title={tr("Shortlist a provider")}
        body={tr("Pick who should quote before we draft a proposal.")}
        to="/discover/matches"
        cta={tr("See matches")}
      />
    );

  if (draft.isPending) return <CardSkeleton rows={6} />;
  if (draft.isError)
    return <ErrorState message="We could not draft the proposal." onRetry={() => draft.refetch()} />;

  const current = proposal ?? draft.data;
  if (!current) return null;

  const requestQuote = () =>
    createQuote.mutate(
      {
        base: current.price,
        currency: current.currency,
        addons: ADDONS.filter((addon) => addons.includes(addon.id)),
        complexity,
        rush,
        teamSize,
        weeks: blueprint.weeks,
        taxable,
      },
      { onSuccess: (result) => setQuote(result) },
    );

  return (
    <div className="space-y-8">
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_360px]">
        <Panel padding="lg" className="space-y-5">
          <SectionHeading
            eyebrow={`${tr("Proposal from")} ${current.candidateName}`}
            title={tr("AI-drafted proposal")}
            description={tr("Drafted from your brief and approved solution design. Every line is editable by both sides before anything is signed.")}
            action={<Badge variant="secondary">{tr("Draft — not binding")}</Badge>}
          />
          <div>
            <Text token="label">{tr("Scope")}</Text>
            <Bullets items={current.scope} tone="positive" />
          </div>
          <div>
            <Text token="label">{tr("Approach")}</Text>
            <Bullets items={current.approach} />
          </div>
          <div>
            <Text token="label">{tr("Deliverables")}</Text>
            <Bullets items={current.deliverables} tone="positive" />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <Text token="label">{tr("Assumptions")}</Text>
              <Bullets items={current.assumptions} />
            </div>
            <div>
              <Text token="label">{tr("Exclusions")}</Text>
              <Bullets items={current.exclusions} />
            </div>
          </div>
          <div>
            <Text token="label">{tr("Risks")}</Text>
            <Bullets items={current.risks} />
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            {current.timeline.map((phase) => (
              <KeyValue key={phase.phase} label={phase.phase} value={`${phase.weeks} week(s)`} />
            ))}
          </div>
          <div className="flex flex-wrap items-center gap-3 rounded-lg border border-border bg-muted/30 p-4">
            <Clock className="size-4 text-muted-foreground" aria-hidden />
            <span className="text-sm text-muted-foreground">
              {tr("Valid until")}{" "}{new Date(current.validUntil).toLocaleDateString()}
            </span>
            <Button variant="outline" className="ms-auto" onClick={() => setProposal(current)}>
              {tr("Save this proposal")}
            </Button>
          </div>
        </Panel>

        <div className="space-y-4">
          <Panel padding="lg" className="space-y-4">
            <div className="flex items-center gap-2">
              <Sparkles className="size-4 text-primary" aria-hidden />
              <Text token="label">{tr("Dynamic quote")}</Text>
            </div>
            <p className="text-sm text-muted-foreground">
              {tr("No package fits exactly? Adjust the variables and we generate a custom quote.")}
            </p>
            <fieldset className="space-y-2">
              <legend className="text-sm font-medium">{tr("Add-ons")}</legend>
              {ADDONS.map((addon) => (
                <label key={addon.id} className="flex items-start gap-3 text-sm">
                  <Checkbox
                    checked={addons.includes(addon.id)}
                    onCheckedChange={(value) =>
                      setAddons((prev) =>
                        value === true ? [...prev, addon.id] : prev.filter((id) => id !== addon.id),
                      )
                    }
                    aria-label={tr(addon.label)}
                  />
                  <span>
                    <span className="font-medium">{tr(addon.label)}</span>{" "}
                    <span className="text-muted-foreground">— {addon.detail}</span>
                    <span className="block text-xs text-muted-foreground">
                      +<MoneyAmount amount={addon.amount} currency={current.currency} maximumFractionDigits={0} />
                    </span>
                  </span>
                </label>
              ))}
            </fieldset>
            <div className="space-y-2">
              <Label>{tr("Complexity adjustment")}{": "}{complexity}%</Label>
              <Slider
                value={[complexity]}
                min={0}
                max={40}
                step={5}
                aria-label={tr("Complexity adjustment")}
                onValueChange={([value]) => setComplexity(value ?? 0)}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="team">{tr("Team size")}</Label>
              <Input
                id="team"
                type="number"
                min={1}
                max={12}
                value={teamSize}
                onChange={(event) => setTeamSize(Math.max(1, Number(event.target.value)))}
              />
            </div>
            <label className="flex items-center justify-between gap-3 text-sm">
              <span>{tr("Compressed timeline")}</span>
              <Switch checked={rush} onCheckedChange={setRush} aria-label={tr("Compressed timeline")} />
            </label>
            <label className="flex items-center justify-between gap-3 text-sm">
              <span>{tr("Taxes apply in my country")}</span>
              <Switch checked={taxable} onCheckedChange={setTaxable} aria-label={tr("Taxes apply")} />
            </label>
            <Button className="w-full" onClick={requestQuote} disabled={createQuote.isPending}>
              {createQuote.isPending ? tr("Generating…") : tr("Generate custom quote")}
            </Button>
            {createQuote.isError ? (
              <p role="alert" className="text-sm text-error">
                {tr("The quote could not be generated. Try again.")}
              </p>
            ) : null}
          </Panel>

          {quote ? (
            <Panel padding="lg" variant="brand" className="space-y-3">
              <Text token="label">{tr("Quote breakdown")}</Text>
              <ul className="space-y-2 text-sm">
                {quote.lines.map((line) => (
                  <li key={line.id} className="flex items-start justify-between gap-4">
                    <span>
                      <span className="font-medium">{tr(line.label)}</span>
                      <span className="block text-xs text-muted-foreground">{line.detail}</span>
                    </span>
                    <span className="whitespace-nowrap font-medium">
                      <MoneyAmount amount={line.amount} currency={quote.currency} maximumFractionDigits={0} />
                    </span>
                  </li>
                ))}
              </ul>
              <div className="flex items-center justify-between border-t border-border pt-3 text-base font-semibold">
                <span>{tr("Total")}</span>
                <span><MoneyAmount amount={quote.total} currency={quote.currency} maximumFractionDigits={0} /></span>
              </div>
              <p className="text-xs text-muted-foreground">{quote.note}</p>
              <div className="space-y-2">
                <Label htmlFor="ask">{tr("Counter or comment (optional")}{")"}</Label>
                <Textarea
                  id="ask"
                  rows={3}
                  value={ask}
                  onChange={(event) => setAsk(event.target.value)}
                  placeholder={tr("e.g. Can we drop support and land two weeks earlier?")}
                />
                <Button variant="outline" className="w-full" onClick={() => void navigate({ to: "/discover/negotiation" })}>
                  {tr("Open negotiation")}{" "}<ArrowRight className="size-4 rtl:-scale-x-100" aria-hidden />
                </Button>
              </div>
            </Panel>
          ) : null}
        </div>
      </div>
    </div>
  );
}

/* ------------------------------- negotiation ------------------------------ */

export function NegotiationThread() {
  const tr = useTr();
  const navigate = useNavigate();
  const { quote, setQuote, shortlist, selectedCandidateId, blueprint, acceptNegotiation, negotiationAccepted, setContract } =
    useEngagementStore();
  const candidate = shortlist.find((c) => c.id === selectedCandidateId) ?? shortlist[0] ?? null;
  const createContract = useCreateContract();
  const requireLogin = useRequireLogin();

  const [entries, setEntries] = useState<NegotiationEntry[]>(() =>
    quote && candidate
      ? [
          {
            id: "n_1",
            author: "provider",
            authorName: candidate.name,
            status: "original",
            amount: quote.total,
            currency: quote.currency,
            weeks: quote.weeks,
            message: "Original quote based on the approved scope.",
            at: new Date().toISOString(),
            expiresAt: new Date(Date.now() + 1000 * 60 * 60 * 24 * 7).toISOString(),
          },
        ]
      : [],
  );
  const [amount, setAmount] = useState(quote ? Math.round(quote.total * 0.9) : 0);
  const [weeks, setWeeks] = useState(quote?.weeks ?? 4);
  const [message, setMessage] = useState("");

  if (!quote || !candidate || !blueprint)
    return (
      <StepGate
        title={tr("Generate a quote first")}
        body={tr("Negotiation tracks changes against a quote, so there has to be one on the table.")}
        to="/discover/proposal"
        cta={tr("Back to proposal")}
      />
    );

  const latest = entries[entries.length - 1];

  const counter = () => {
    setEntries((prev) => [
      ...prev,
      {
        id: `n_${prev.length + 1}`,
        author: "client",
        authorName: "You",
        status: "countered",
        amount,
        currency: quote.currency,
        weeks,
        message: message || "Counteroffer submitted.",
        at: new Date().toISOString(),
        expiresAt: new Date(Date.now() + 1000 * 60 * 60 * 48).toISOString(),
      },
    ]);
    setMessage("");
  };

  const acceptTerms = () => {
    if (!requireLogin()) return;
    const agreed = latest?.amount ?? quote.total;
    const agreedWeeks = latest?.weeks ?? quote.weeks;
    const nextQuote = { ...quote, total: agreed, weeks: agreedWeeks };
    setQuote(nextQuote);
    setEntries((prev) => [
      ...prev,
      {
        id: `n_${prev.length + 1}`,
        author: "client",
        authorName: "You",
        status: "accepted",
        amount: agreed,
        currency: quote.currency,
        weeks: agreedWeeks,
        message: "Terms accepted. Moving to contract review.",
        at: new Date().toISOString(),
        expiresAt: null,
      },
    ]);
    acceptNegotiation(true);
    createContract.mutate(
      {
        quote: nextQuote,
        providerName: candidate.name,
        engagement: blueprint.title,
        blueprint,
      },
      {
        onSuccess: (contract) => {
          setContract(contract);
          void navigate({ to: "/discover/contract" });
        },
      },
    );
  };

  const statusTone: Record<NegotiationEntry["status"], string> = {
    original: "secondary",
    countered: "outline",
    accepted: "default",
    rejected: "destructive",
    expired: "secondary",
  };

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
      <Panel padding="lg" className="space-y-4">
        <Text token="label">{tr("Negotiation history")}</Text>
        <ol className="space-y-3">
          {entries.map((entry) => (
            <li key={entry.id} className="rounded-lg border border-border p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-sm font-medium">{entry.authorName}</span>
                <Badge variant={statusTone[entry.status] as "default" | "secondary" | "outline" | "destructive"} className="capitalize">
                  {tr(entry.status)}
                </Badge>
              </div>
              <p className="mt-1 text-sm text-muted-foreground">{entry.message}</p>
              <div className="mt-2 flex flex-wrap gap-4 text-sm">
                <span className="font-semibold"><MoneyAmount amount={entry.amount} currency={entry.currency} maximumFractionDigits={0} /></span>
                <span className="text-muted-foreground">{entry.weeks}{" "}{tr("weeks")}</span>
                {entry.expiresAt ? (
                  <span className="text-muted-foreground">
                    {tr("Expires")}{" "}{new Date(entry.expiresAt).toLocaleDateString()}
                  </span>
                ) : null}
              </div>
            </li>
          ))}
        </ol>
      </Panel>

      <div className="space-y-4">
        <Panel padding="lg" className="space-y-3">
          <Text token="label">{tr("Make a counteroffer")}</Text>
          <div className="space-y-1.5">
            <Label htmlFor="amount">{tr("Amount")}{" ("}{quote.currency})</Label>
            <Input
              id="amount"
              type="number"
              value={amount}
              onChange={(event) => setAmount(Number(event.target.value))}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="weeks">{tr("Timeline (weeks")}{")"}</Label>
            <Input
              id="weeks"
              type="number"
              min={1}
              value={weeks}
              onChange={(event) => setWeeks(Math.max(1, Number(event.target.value)))}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="note">{tr("Message")}</Label>
            <Textarea id="note" rows={3} value={message} onChange={(event) => setMessage(event.target.value)} />
          </div>
          <Button variant="outline" className="w-full" onClick={counter}>
            {tr("Send counteroffer")}
          </Button>
        </Panel>

        <Panel padding="lg" variant="brand" className="space-y-3">
          <Text token="label">{tr("Accept current terms")}</Text>
          <p className="text-sm text-muted-foreground">
            {tr("Accepting generates the contract for review. You still review and sign before any money moves.")}
          </p>
          <ConfirmAction
            trigger={
              <Button className="w-full" disabled={negotiationAccepted || createContract.isPending}>
                <FileSignature className="size-4" aria-hidden />
                {negotiationAccepted ? tr("Terms accepted") : tr("Accept terms")}
              </Button>
            }
            title={tr("Accept these terms?")}
            description={tr("This locks the commercial terms and generates a contract for review. No payment is taken at this step.")}
            details={[
              { label: "Provider", value: candidate.name },
              { label: "Amount", value: <MoneyAmount amount={latest?.amount ?? quote.total} currency={quote.currency} maximumFractionDigits={0} /> },
              { label: "Timeline", value: `${latest?.weeks ?? quote.weeks} weeks` },
            ]}
            acknowledgement={tr("I understand this fixes the commercial terms and creates a contract to review.")}
            confirmLabel={tr("Accept and generate contract")}
            pending={createContract.isPending}
            error={createContract.isError ? "The contract could not be generated. Try again." : null}
            onConfirm={acceptTerms}
          />
        </Panel>
      </div>
    </div>
  );
}
