/**
 * Squad builder (Spec 11 task 6). Pick a solution and a budget: the server proposes one person
 * per role (only people who list a rate in your currency; no price is invented). Save the squad,
 * draft ONE contract for it, and read the single invoice with its internal split.
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Panel } from "@/design-system/primitives";
import { useSolutions } from "@/hooks/use-platform-data";
import { buyingFor } from "@/i18n/buying";
import { useI18n } from "@/i18n/provider";
import { AppShell } from "@/layouts/app-shell";
import { IS_MOCK_TRANSPORT, toApiError } from "@/services/api-client";
import { buyingService, type SquadInvoice, type TeamRequestRow } from "@/services/buying";

import { canPreviewSquad, squadActions } from "./buying-logic";

function Invoice({ id }: { id: string }) {
  const { locale, formatMoney } = useI18n();
  const b = buyingFor(locale);
  const q = useQuery({ queryKey: ["buying", "invoice", id], queryFn: () => buyingService.squadInvoice(id) });
  const inv: SquadInvoice | undefined = q.data;
  if (!inv) return null;
  return (
    <div className="space-y-1 rounded-md border border-border p-3 text-sm" data-testid="squad-invoice">
      <p className="font-medium">
        {b.sqInvoice} <bdi dir="ltr">{inv.reference}</bdi>
      </p>
      <ul>
        {inv.lines.map((l) => (
          <li key={`${l.role}-${l.name}`} className="flex justify-between gap-3">
            <span>
              <bdi dir="auto">{l.role}</bdi>: <bdi dir="auto">{l.name}</bdi>
            </span>
            <bdi>{formatMoney(Number(l.amount), inv.currency)}</bdi>
          </li>
        ))}
      </ul>
      <p className="font-medium">
        {b.sqTotal}: <bdi>{formatMoney(Number(inv.total), inv.currency)}</bdi>
      </p>
      <p className="text-xs text-muted-foreground">{b.sqInvoiceNote}</p>
    </div>
  );
}

function Saved({ s }: { s: TeamRequestRow }) {
  const { locale, formatMoney } = useI18n();
  const b = buyingFor(locale);
  const client = useQueryClient();
  const draft = useMutation({
    mutationFn: () => buyingService.squadContract(s.id),
    onSuccess: () => void client.invalidateQueries({ queryKey: ["buying", "squads"] }),
  });
  const act = squadActions(s);
  return (
    <Panel className="space-y-2 text-sm">
      <p className="font-medium">
        {b.sqTotal}: <bdi>{formatMoney(Number(s.total), s.currency)}</bdi> · <bdi>{s.assignments.length}</bdi>
      </p>
      {s.gaps.length > 0 ? (
        <p className="text-muted-foreground">
          {b.sqGaps}: <bdi dir="auto">{s.gaps.join(", ")}</bdi>
        </p>
      ) : null}
      {act.canDraftContract ? (
        <Button size="sm" disabled={draft.isPending} onClick={() => draft.mutate()}>
          {b.sqContract}
        </Button>
      ) : null}
      {draft.isSuccess ? <p role="status" className="text-success">{b.sqContractDone}</p> : null}
      {draft.isError ? (
        <p role="alert" className="text-destructive">
          {toApiError(draft.error).message || b.failed}
        </p>
      ) : null}
      {act.hasContract && s.contractId ? (
        <>
          <Button asChild size="sm" variant="outline">
            <Link to="/contracts/$contractId" params={{ contractId: s.contractId }}>
              {b.sqOpenContract}
            </Link>
          </Button>
          <Invoice id={s.id} />
        </>
      ) : null}
    </Panel>
  );
}

export function SquadPage() {
  const { tr, locale, formatMoney } = useI18n();
  const b = buyingFor(locale);
  const client = useQueryClient();
  const solutions = useSolutions({});
  const [solutionId, setSolutionId] = useState("");
  const [budget, setBudget] = useState("");
  const [currency, setCurrency] = useState("EGP");
  const ready = canPreviewSquad(solutionId, budget, currency);
  const preview = useMutation({ mutationFn: () => buyingService.previewSquad(solutionId, budget, currency) });
  const save = useMutation({
    mutationFn: () => buyingService.saveSquad(solutionId, budget, currency),
    onSuccess: () => void client.invalidateQueries({ queryKey: ["buying", "squads"] }),
  });
  const mine = useQuery({ queryKey: ["buying", "squads"], queryFn: buyingService.squads, enabled: !IS_MOCK_TRANSPORT });
  const p = preview.data;
  return (
    <AppShell title={b.sqTitle} description={b.sqLead}>
      <div className="space-y-6">
        <Panel className="space-y-3">
          <form
            className="grid gap-3 sm:grid-cols-3"
            onSubmit={(e) => {
              e.preventDefault();
              if (ready) preview.mutate();
            }}
          >
            <div className="space-y-1.5">
              <Label htmlFor="sq-solution">{b.sqSolution}</Label>
              <select
                id="sq-solution"
                value={solutionId}
                onChange={(e) => setSolutionId(e.target.value)}
                className="h-9 w-full rounded-md border border-input bg-background px-2 text-sm"
              >
                <option value="" />
                {(solutions.data?.results ?? []).map((s) => (
                  <option key={s.id} value={s.id}>
                    {locale === "ar" && s.titleAr ? s.titleAr : tr(s.title)}
                  </option>
                ))}
              </select>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="sq-budget">{b.sqBudget}</Label>
              <Input id="sq-budget" dir="ltr" inputMode="decimal" value={budget} onChange={(e) => setBudget(e.target.value)} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="sq-cur">{b.sqCurrency}</Label>
              <Input id="sq-cur" dir="ltr" maxLength={3} value={currency} onChange={(e) => setCurrency(e.target.value.toUpperCase())} />
            </div>
            <div className="sm:col-span-3">
              <Button type="submit" disabled={!ready || preview.isPending}>
                {b.sqPreview}
              </Button>
            </div>
          </form>
          {preview.isError ? (
            <p role="alert" className="text-sm text-destructive">
              {toApiError(preview.error).message || b.failed}
            </p>
          ) : null}
          {p ? (
            <div className="space-y-2 text-sm" data-testid="squad-preview">
              <table className="w-full">
                <thead>
                  <tr className="text-start text-muted-foreground">
                    <th className="text-start">{b.sqRole}</th>
                    <th className="text-start">{b.sqPerson}</th>
                    <th className="text-start">{b.sqCost}</th>
                  </tr>
                </thead>
                <tbody>
                  {p.assignments.map((a) => (
                    <tr key={`${a.role}-${a.providerId}`}>
                      <td><bdi dir="auto">{a.role}</bdi></td>
                      <td><bdi dir="auto">{a.name}</bdi></td>
                      <td><bdi>{formatMoney(Number(a.cost), currency)}</bdi></td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {p.gaps.length > 0 ? (
                <p className="text-muted-foreground">
                  {b.sqGaps}: <bdi dir="auto">{p.gaps.join(", ")}</bdi>
                </p>
              ) : null}
              <p className="font-medium">
                {b.sqTotal}: <bdi>{formatMoney(Number(p.total), currency)}</bdi>
              </p>
              <Button size="sm" disabled={save.isPending || p.assignments.length === 0} onClick={() => save.mutate()}>
                {b.sqSave}
              </Button>
              {save.isSuccess ? <span role="status" className="ms-3 text-success">{b.sqSaved}</span> : null}
            </div>
          ) : null}
        </Panel>
        <section className="space-y-3">
          <h2 className="text-lg font-semibold">{b.sqMine}</h2>
          {(mine.data?.results ?? []).map((s) => (
            <Saved key={s.id} s={s} />
          ))}
        </section>
      </div>
    </AppShell>
  );
}
