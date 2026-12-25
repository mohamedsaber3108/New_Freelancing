/** Freelancer growth OS building blocks (Spec 10): strength, import, alerts, proposal assistant. */
import { Link } from "@tanstack/react-router";
import { Check, Circle, Download, Link2, Sparkles, Trash2 } from "lucide-react";
import { useState } from "react";

import { AiDisclosureBadge } from "@/components/ai/ai-refined";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Panel } from "@/design-system/primitives";
import { MetricBar, Section } from "@/features/freelancer/kit";
import { draftPayload, canSaveDraft, quotaBlocked } from "@/features/freelancer/growth-logic";
import { ProActions, ProfileUrlForm } from "@/features/freelancer/pro-panels";
import {
  useCreateDraftProposal,
  useDeleteSavedSearch,
  useEntitlements,
  useImportPortfolio,
  usePricingStats,
  useProfileStrength,
  useSavedSearches,
  useSaveSearch,
  useUpdateSavedSearch,
} from "@/hooks/use-freelancer";
import { useAiRun } from "@/hooks/use-ai-run";
import { useI18n } from "@/i18n/provider";
import { toApiError } from "@/services/api-client";
import { aiRunService } from "@/services/ai";
import type { Opportunity, PortfolioImportPreview, PortfolioItem } from "@/types/freelancer";
import { useMutation } from "@tanstack/react-query";

/** English source text for each profile check. Arabic lives in src/i18n/phrases.ts. */
const STRENGTH_LABEL: Record<string, string> = {
  photo: "Add a profile photo",
  headline: "Write a headline",
  skills: "Add at least 3 skills",
  skill_evidence: "Add evidence to one of your skills",
  portfolio: "Add a portfolio item",
  rates: "Set your rate",
  availability: "Set your weekly hours",
  verification: "Verify your identity",
};

const selectClass =
  "h-9 rounded-md border border-input bg-background px-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring";

/* ------------------------------ profile strength ------------------------------ */

export function ProfileStrengthCard() {
  const { tr } = useI18n();
  const strength = useProfileStrength();
  return (
    <Section
      title={tr("Profile strength")}
      description={tr("Each step below is checked against your real profile.")}
    >
      <AsyncState query={strength} skeleton={<GridSkeleton count={1} />}>
        {(data) => (
          <Panel className="space-y-4">
            <MetricBar label={tr("Profile strength")} value={data.score} hint={`${data.score} / 100`} />
            <ul className="grid gap-2 sm:grid-cols-2">
              {data.items.map((item) => (
                <li key={item.id} className="flex items-center gap-2 text-sm">
                  {item.done ? (
                    <Check className="size-4 shrink-0 text-success" aria-label={tr("Done")} />
                  ) : (
                    <Circle className="size-4 shrink-0 text-muted-foreground" aria-label={tr("To do")} />
                  )}
                  {item.done ? (
                    <span className="text-muted-foreground">{tr(STRENGTH_LABEL[item.id] ?? item.id)}</span>
                  ) : (
                    <Link to={item.href as never} className="font-medium hover:underline">
                      {tr(STRENGTH_LABEL[item.id] ?? item.id)}
                    </Link>
                  )}
                </li>
              ))}
            </ul>
            {data.nextActions.length === 0 ? (
              <p className="text-sm text-success">{tr("Your profile is complete.")}</p>
            ) : null}
          </Panel>
        )}
      </AsyncState>
    </Section>
  );
}

/* ------------------------------- Pro and quota -------------------------------- */

const PRO_BENEFITS = [
  "Unlimited proposals each month",
  "An AI assistant allowance for proposals",
  "A profile boost in eligible search results, always shown as Promoted",
  "Advanced analytics",
  "A custom profile address",
];

export function PlanPanel() {
  const { tr, formatMoney } = useI18n();
  const ent = useEntitlements();
  return (
    <AsyncState query={ent} skeleton={<GridSkeleton count={1} />}>
      {(data) => (
        <Section title={tr("Your plan")}>
          <Panel className="space-y-3 text-sm">
            <p>
              {data.proposals.unlimited
                ? tr("You can send as many proposals as you like.")
                : `${tr("Free proposals left this month")}: ${data.proposals.remaining} / ${data.proposals.limit}`}
            </p>
            {data.pro.enabled ? (
              <div className="space-y-2">
                <div className="flex items-center gap-2">
                  <p className="font-medium">{tr("Freelancer Pro")}</p>
                  {data.pro.active ? <Badge>{tr("Active")}</Badge> : null}
                </div>
                <ul className="list-disc space-y-1 ps-5 text-muted-foreground">
                  {PRO_BENEFITS.map((b) => (
                    <li key={b}>{tr(b)}</li>
                  ))}
                </ul>
                <ProActions pro={data.pro} />
                {data.pro.entitlements.includes("custom_profile_url") ? <ProfileUrlForm /> : null}
                {data.pro.prices.length === 0 ? (
                  <p className="text-muted-foreground">{tr("No price has been set for Freelancer Pro.")}</p>
                ) : (
                  <ul className="text-muted-foreground">
                    {data.pro.prices.map((p) => (
                      <li key={p.interval}>
                        {tr(p.interval === "annual" ? "Per year" : "Per month")}:{" "}
                        <bdi>{formatMoney(Number(p.amount), p.currency)}</bdi>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            ) : null}
          </Panel>
        </Section>
      )}
    </AsyncState>
  );
}

/* ----------------------------- portfolio import ------------------------------- */

function importErrorText(error: unknown, tr: (s: string) => string): string {
  const e = toApiError(error);
  if (e.status === 404) return tr("Import from a link is switched off on this server.");
  if (e.status === 429) return tr("Too many tries. Wait a minute and try again.");
  return e.message || tr("This link could not be imported.");
}

export function PortfolioImportPanel() {
  const { tr } = useI18n();
  const imp = useImportPortfolio();
  const [url, setUrl] = useState("");
  const [saved, setSaved] = useState<PortfolioItem | null>(null);
  const [preview, setPreview] = useState<PortfolioImportPreview | null>(null);

  const run = (save: boolean) =>
    imp.mutate(
      { url: url.trim(), save },
      {
        onSuccess: (data) => {
          if (save) {
            setSaved(data as PortfolioItem);
            setPreview(null);
          } else {
            setPreview(data as PortfolioImportPreview);
            setSaved(null);
          }
        },
      },
    );

  return (
    <Section
      title={tr("Import from a link")}
      description={tr("GitHub repositories, Behance projects and Dribbble shots. We read the public title and description only.")}
    >
      <Panel className="space-y-3">
        <form
          className="flex flex-wrap items-end gap-2"
          onSubmit={(event) => {
            event.preventDefault();
            run(false);
          }}
        >
          <div className="min-w-[16rem] flex-1 space-y-1.5">
            <Label htmlFor="import-url">{tr("Project link")}</Label>
            <Input
              id="import-url"
              type="url"
              inputMode="url"
              dir="ltr"
              value={url}
              onChange={(event) => setUrl(event.target.value)}
              placeholder="https://github.com/your-name/your-project"
            />
          </div>
          <Button type="submit" size="sm" variant="outline" disabled={imp.isPending || url.trim().length < 12}>
            <Link2 className="size-4" aria-hidden />
            {imp.isPending ? tr("Reading…") : tr("Preview")}
          </Button>
        </form>
        {imp.isError ? (
          <p role="alert" className="text-sm text-error">
            {importErrorText(imp.error, tr)}
          </p>
        ) : null}
        {preview ? (
          <div className="space-y-2 rounded-lg border border-border p-3 text-sm">
            <p className="font-medium">{tr(preview.title)}</p>
            {preview.description ? <p className="text-muted-foreground">{tr(preview.description)}</p> : null}
            <p className="text-xs text-muted-foreground" dir="ltr">
              {preview.sourceUrl}
            </p>
            <Button size="sm" disabled={imp.isPending} onClick={() => run(true)}>
              {tr("Add to my portfolio")}
            </Button>
          </div>
        ) : null}
        {saved ? (
          <p role="status" className="text-sm text-success">
            {tr("Added to your portfolio")}: {tr(saved.title)}
          </p>
        ) : null}
      </Panel>
    </Section>
  );
}

/* ------------------------------ saved searches -------------------------------- */

export function SavedSearchesPanel() {
  const { tr } = useI18n();
  const list = useSavedSearches();
  const save = useSaveSearch();
  const update = useUpdateSavedSearch();
  const remove = useDeleteSavedSearch();
  const [query, setQuery] = useState("");
  const [skills, setSkills] = useState("");
  const [minBudget, setMinBudget] = useState("");
  const [mode, setMode] = useState<"instant" | "digest">("digest");

  const skillList = skills
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
  const budget = Number(minBudget);
  const filters = {
    ...(query.trim() ? { query: query.trim() } : {}),
    ...(skillList.length ? { skills: skillList } : {}),
    ...(budget > 0 ? { minBudget: Math.round(budget) } : {}),
  };
  const canSave = Object.keys(filters).length > 0;

  return (
    <Section
      title={tr("Saved searches and alerts")}
      description={tr("A strong match on an instant search reaches you at once. Other matches arrive in one daily digest.")}
    >
      <Panel className="space-y-4">
        <form
          className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4"
          onSubmit={(event) => {
            event.preventDefault();
            if (!canSave) return;
            save.mutate(
              { name: "", filters, alertMode: mode },
              {
                onSuccess: () => {
                  setQuery("");
                  setSkills("");
                  setMinBudget("");
                },
              },
            );
          }}
        >
          <div className="space-y-1.5">
            <Label htmlFor="ss-query">{tr("Words")}</Label>
            <Input id="ss-query" value={query} onChange={(e) => setQuery(e.target.value)} />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="ss-skills">{tr("Skills, separated by commas")}</Label>
            <Input id="ss-skills" value={skills} onChange={(e) => setSkills(e.target.value)} />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="ss-budget">{tr("Minimum budget")}</Label>
            <Input
              id="ss-budget"
              type="number"
              min={0}
              inputMode="numeric"
              value={minBudget}
              onChange={(e) => setMinBudget(e.target.value)}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="ss-mode">{tr("Alerts")}</Label>
            <div className="flex gap-2">
              <select
                id="ss-mode"
                className={selectClass}
                value={mode}
                onChange={(e) => setMode(e.target.value === "instant" ? "instant" : "digest")}
              >
                <option value="digest">{tr("Daily digest")}</option>
                <option value="instant">{tr("Instant for strong matches")}</option>
              </select>
              <Button type="submit" size="sm" disabled={!canSave || save.isPending}>
                {tr("Save search")}
              </Button>
            </div>
          </div>
        </form>
        {save.isError ? (
          <p role="alert" className="text-sm text-error">
            {toApiError(save.error).message}
          </p>
        ) : null}

        <AsyncState
          query={list}
          skeleton={<GridSkeleton count={1} />}
          isEmpty={(d) => d.results.length === 0}
          empty={<p className="text-sm text-muted-foreground">{tr("You have no saved searches yet.")}</p>}
        >
          {(data) => (
            <ul className="divide-y divide-border">
              {data.results.map((s) => (
                <li key={s.id} className="flex flex-wrap items-center justify-between gap-3 py-2 text-sm">
                  <div className="min-w-0 space-y-0.5">
                    <p className="truncate font-medium">
                      {[s.filters.query, ...(s.filters.skills ?? [])].filter(Boolean).join(" · ") ||
                        tr("Budget only")}
                    </p>
                    {s.filters.minBudget ? (
                      <p className="text-xs text-muted-foreground">
                        {tr("Minimum budget")}: <bdi>{s.filters.minBudget}</bdi>
                      </p>
                    ) : null}
                  </div>
                  <div className="flex items-center gap-2">
                    <select
                      aria-label={tr("Alerts")}
                      className={selectClass}
                      value={s.alertMode}
                      onChange={(e) =>
                        update.mutate({ id: s.id, alertMode: e.target.value === "instant" ? "instant" : "digest" })
                      }
                    >
                      <option value="digest">{tr("Daily digest")}</option>
                      <option value="instant">{tr("Instant for strong matches")}</option>
                    </select>
                    <Button
                      size="sm"
                      variant={s.active ? "outline" : "default"}
                      aria-pressed={s.active}
                      onClick={() => update.mutate({ id: s.id, active: !s.active })}
                    >
                      {s.active ? tr("Alerts on") : tr("Alerts off")}
                    </Button>
                    <Button
                      size="icon"
                      variant="ghost"
                      aria-label={tr("Delete")}
                      onClick={() => remove.mutate(s.id)}
                    >
                      <Trash2 className="size-4" aria-hidden />
                    </Button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </AsyncState>
      </Panel>
    </Section>
  );
}

/* ------------------------------ pricing stats --------------------------------- */

export function PricingStatsCard({ requestId }: { requestId: string }) {
  const { tr, formatMoney } = useI18n();
  const stats = usePricingStats(requestId);
  return (
    <div className="space-y-1 rounded-lg border border-border p-3 text-sm" data-testid="pricing-stats">
      <p className="text-xs uppercase tracking-[0.08em] text-muted-foreground">
        {tr("Accepted prices for similar work")}
      </p>
      {stats.isPending ? <p className="text-muted-foreground">{tr("Loading…")}</p> : null}
      {stats.isError ? <p className="text-muted-foreground">{tr("Price data is not available right now.")}</p> : null}
      {stats.data?.available ? (
        <>
          <p>
            {tr("Middle half of accepted prices")}:{" "}
            <bdi>
              {formatMoney(Number(stats.data.p25), stats.data.currency)} –{" "}
              {formatMoney(Number(stats.data.p75), stats.data.currency)}
            </bdi>
          </p>
          <p>
            {tr("Median")}: <bdi>{formatMoney(Number(stats.data.p50), stats.data.currency)}</bdi>
          </p>
          <p className="text-xs text-muted-foreground">
            {tr("Based on")} <bdi>{stats.data.sample}</bdi> {tr("accepted proposals")}
          </p>
        </>
      ) : null}
      {stats.data && !stats.data.available ? (
        <p className="text-muted-foreground">
          {tr("Not enough accepted proposals yet to show prices.")}{" "}
          <bdi>
            {stats.data.sample} / {stats.data.minSample}
          </bdi>
        </p>
      ) : null}
    </div>
  );
}

/* --------------------------- proposal assistant ------------------------------- */

type DraftBaseline = {
  requirements: { currency: string };
  fit: { readiness: string; matchedSkills: string[]; skillGaps: string[] };
  plan: { price: { min: number | null; max: number | null }; assumptionsNote: string };
  questionsForClient: string[];
  proposal: string;
};

export function ProposalAssistant({ opportunity }: { opportunity: Opportunity }) {
  const { tr } = useI18n();
  const ent = useEntitlements();
  const save = useCreateDraftProposal();
  const draft = useMutation({
    mutationFn: () =>
      aiRunService.run<DraftBaseline>("proposal.draft", {
        project: `${opportunity.title}\n\n${opportunity.summary}`.slice(0, 8000),
        clientName: opportunity.client.name,
      }),
    onSuccess: (data) => setLetter(data.baseline.proposal),
  });
  const [letter, setLetter] = useState("");
  const [price, setPrice] = useState("");
  const [currency, setCurrency] = useState("");
  const [timeline, setTimeline] = useState("");
  const [open, setOpen] = useState(false);
  const [saved, setSaved] = useState(false);
  const baseline = draft.data?.baseline;
  const run = useAiRun<{ proposal?: string }>(draft.data?.ai.runId);
  const refinedLetter = run.refined?.proposal ?? null;
  const quota = ent.data?.proposals;
  const blocked = quotaBlocked(quota);
  const canSave = canSaveDraft(letter, price, currency);

  if (!open) {
    return (
      <Button
        size="sm"
        variant="outline"
        onClick={() => {
          setOpen(true);
          draft.mutate();
        }}
      >
        <Sparkles className="size-4" aria-hidden />
        {tr("Draft a proposal")}
      </Button>
    );
  }

  return (
    <Panel className="space-y-4" data-testid="proposal-assistant">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="text-sm font-semibold">{tr("Proposal assistant")}</h4>
        <p className="text-xs text-muted-foreground">
          {tr("This is a draft. Edit it, then review and send it from Proposals.")}
        </p>
      </div>

      {draft.isPending ? <p className="text-sm text-muted-foreground">{tr("Drafting…")}</p> : null}
      {draft.isError ? (
        <p role="alert" className="text-sm text-error">
          {tr("Drafting failed.")}{" "}
          <Button type="button" variant="link" className="h-auto p-0 align-baseline text-inherit underline" onClick={() => draft.mutate()}>
            {tr("Try again")}
          </Button>
        </p>
      ) : null}

      {baseline ? (
        <div className="grid gap-3 md:grid-cols-2">
          <div className="space-y-1 text-sm">
            <p className="text-xs uppercase tracking-[0.08em] text-muted-foreground">{tr("How you fit")}</p>
            <p>
              {baseline.fit.matchedSkills.length
                ? `${tr("Skills that match")}: ${baseline.fit.matchedSkills.join(", ")}`
                : tr("None of your listed skills match this request.")}
            </p>
            {baseline.fit.skillGaps.length ? (
              <p className="text-muted-foreground">
                {tr("Skills you have not listed")}: {baseline.fit.skillGaps.join(", ")}
              </p>
            ) : null}
            {baseline.plan.price.min !== null && baseline.plan.price.max !== null ? (
              <p className="text-muted-foreground">
                {tr("Rough band from your own rates")}: <bdi>{baseline.plan.price.min} – {baseline.plan.price.max}</bdi>{" "}
                ({tr("an assumption, not data")})
              </p>
            ) : null}
          </div>
          <PricingStatsCard requestId={opportunity.id} />
        </div>
      ) : null}

      {baseline ? (
        <div className="space-y-3">
          {refinedLetter ? (
            <div className="flex flex-wrap items-center gap-2 rounded-lg border border-border p-2 text-sm">
              <AiDisclosureBadge />
              <span className="text-muted-foreground">{tr("A reworded version is ready.")}</span>
              <Button size="sm" variant="outline" onClick={() => setLetter(refinedLetter)}>
                {tr("Use it")}
              </Button>
            </div>
          ) : null}
          <div className="space-y-1.5">
            <Label htmlFor={`letter-${opportunity.id}`}>{tr("Cover letter")}</Label>
            <Textarea
              id={`letter-${opportunity.id}`}
              rows={9}
              value={letter}
              onChange={(event) => setLetter(event.target.value)}
            />
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="space-y-1.5">
              <Label htmlFor={`price-${opportunity.id}`}>{tr("Your price")}</Label>
              <Input
                id={`price-${opportunity.id}`}
                type="number"
                min={0}
                inputMode="decimal"
                value={price}
                onChange={(event) => setPrice(event.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor={`cur-${opportunity.id}`}>{tr("Currency")}</Label>
              <Input
                id={`cur-${opportunity.id}`}
                dir="ltr"
                maxLength={3}
                value={currency}
                onChange={(event) => setCurrency(event.target.value.toUpperCase())}
                placeholder={tr("EGP")}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor={`tl-${opportunity.id}`}>{tr("Timeline")}</Label>
              <Input id={`tl-${opportunity.id}`} value={timeline} onChange={(event) => setTimeline(event.target.value)} />
            </div>
          </div>
          {blocked ? (
            <p role="alert" className="text-sm text-error">
              {tr("You have used your free proposals for this month.")}
            </p>
          ) : null}
          <div className="flex flex-wrap items-center gap-3">
            <Button
              size="sm"
              disabled={!canSave || save.isPending || saved}
              onClick={() =>
                save.mutate(
                  draftPayload({ requestId: opportunity.id, letter, price, currency, timeline }),
                  { onSuccess: () => setSaved(true) },
                )
              }
            >
              {save.isPending ? tr("Saving…") : tr("Save as my draft")}
            </Button>
            {saved ? (
              <p role="status" className="text-sm text-success">
                {tr("Saved as a draft.")}{" "}
                <Link to="/freelancer/proposals" className="underline">
                  {tr("Review and send it in Proposals")}
                </Link>
              </p>
            ) : null}
            {save.isError ? (
              <p role="alert" className="text-sm text-error">
                {toApiError(save.error).message}
              </p>
            ) : null}
          </div>
        </div>
      ) : null}
    </Panel>
  );
}

/* ------------------------------- CSV download -------------------------------- */

/** Save text as a file from the browser. */
export function downloadText(filename: string, text: string) {
  const blob = new Blob([text], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export function DownloadIcon() {
  return <Download className="size-4" aria-hidden />;
}

/* ------------------------------- time away ------------------------------------ */

type Vacation = { from: string; to: string; label: string };

/** Vacation ranges. Matching treats you as unavailable inside a range. */
export function VacationEditor({
  vacations,
  pending,
  onSave,
}: {
  vacations: Vacation[];
  pending: boolean;
  onSave: (next: Vacation[]) => void;
}) {
  const { tr } = useI18n();
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [label, setLabel] = useState("");
  const invalid = !from || !to || to < from;
  return (
    <div className="space-y-3">
      {vacations.length === 0 ? (
        <p className="text-sm text-muted-foreground">{tr("No time away is set.")}</p>
      ) : (
        <ul className="space-y-2 text-sm">
          {vacations.map((v) => (
            <li key={`${v.from}-${v.to}`} className="flex items-center justify-between gap-3">
              <span>{tr(v.label) || tr("Time away")}</span>
              <span className="flex items-center gap-2 text-muted-foreground">
                <bdi>
                  {v.from} → {v.to}
                </bdi>
                <Button
                  size="icon"
                  variant="ghost"
                  aria-label={tr("Remove")}
                  disabled={pending}
                  onClick={() => onSave(vacations.filter((x) => x !== v))}
                >
                  <Trash2 className="size-4" aria-hidden />
                </Button>
              </span>
            </li>
          ))}
        </ul>
      )}
      <form
        className="grid gap-3 sm:grid-cols-4"
        onSubmit={(event) => {
          event.preventDefault();
          if (invalid) return;
          onSave([...vacations, { from, to, label: label.trim() }]);
          setFrom("");
          setTo("");
          setLabel("");
        }}
      >
        <div className="space-y-1.5">
          <Label htmlFor="vac-from">{tr("From")}</Label>
          <Input id="vac-from" type="date" value={from} onChange={(e) => setFrom(e.target.value)} />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="vac-to">{tr("To")}</Label>
          <Input id="vac-to" type="date" value={to} min={from} onChange={(e) => setTo(e.target.value)} />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="vac-label">{tr("Label")}</Label>
          <Input id="vac-label" value={label} maxLength={80} onChange={(e) => setLabel(e.target.value)} />
        </div>
        <div className="flex items-end">
          <Button type="submit" size="sm" disabled={invalid || pending}>
            {tr("Add time away")}
          </Button>
        </div>
      </form>
    </div>
  );
}
