/**
 * Guaranteed price from estimates (Spec 11 task 4). The client asks; invited providers send
 * estimates; the server closes the request and shows one price only when enough arrived.
 * `InvitedEstimates` is the provider side. Live API only: demo mode says so.
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Panel } from "@/design-system/primitives";
import { useSession } from "@/hooks/use-session";
import { buyingFor } from "@/i18n/buying";
import { useI18n } from "@/i18n/provider";
import { IS_MOCK_TRANSPORT, toApiError } from "@/services/api-client";
import { buyingService } from "@/services/buying";

import { DEADLINE_HOURS, MAX_BRIEF, canAskEstimate, canSendEstimate, estimateState } from "./buying-logic";

export function EstimatePanel({ solutionId }: { solutionId: string }) {
  const { locale, formatMoney, formatDate } = useI18n();
  const b = buyingFor(locale);
  const { user } = useSession();
  const client = useQueryClient();
  const [brief, setBrief] = useState("");
  const [hours, setHours] = useState<number>(72);
  const [requestId, setRequestId] = useState<string | null>(null);
  const ask = useMutation({
    mutationFn: () => buyingService.openEstimate(solutionId, brief, hours),
    onSuccess: (r) => setRequestId(r.id),
  });
  const status = useQuery({
    queryKey: ["buying", "estimate", requestId],
    queryFn: () => buyingService.estimate(requestId as string),
    enabled: requestId !== null && !IS_MOCK_TRANSPORT,
    refetchInterval: 30_000,
  });
  if (IS_MOCK_TRANSPORT) return null;
  const req = status.data ?? ask.data;
  const state = req ? estimateState(req) : null;
  return (
    <Panel className="space-y-3" data-testid="estimate-panel">
      <h3 className="text-lg font-semibold">{b.estTitle}</h3>
      <p className="text-sm text-muted-foreground">{b.estLead}</p>
      {!user ? (
        <p className="text-sm">{b.estSignIn}</p>
      ) : req ? (
        <div className="space-y-2 text-sm">
          {state === "priced" && req.price ? (
            <>
              <p className="text-2xl font-semibold">
                <bdi>{formatMoney(Number(req.price.amount), req.price.currency)}</bdi>
              </p>
              <p className="text-muted-foreground">
                {b.estBasis}. {b.estSample}: <bdi>{req.price.sampleSize}</bdi>
              </p>
              {req.offeredFirst && req.offeredFirst.length > 0 ? (
                <p>
                  {b.estOfferedFirst}: <bdi dir="auto">{req.offeredFirst.join(", ")}</bdi>
                </p>
              ) : null}
            </>
          ) : state === "not_enough" ? (
            <p role="status">{req.message ?? b.estNotEnough}</p>
          ) : (
            <p role="status">
              {b.estOpen} ({formatDate(req.deadline)}). {b.estReceived}: <bdi>{req.received ?? 0}</bdi> ·{" "}
              {b.estInvited}: <bdi>{req.invited ?? 0}</bdi>
            </p>
          )}
        </div>
      ) : (
        <form
          className="space-y-3"
          onSubmit={(e) => {
            e.preventDefault();
            if (canAskEstimate(brief, hours)) ask.mutate();
          }}
        >
          <div className="space-y-1.5">
            <Label htmlFor="est-brief">{b.estBrief}</Label>
            <Textarea id="est-brief" rows={3} maxLength={MAX_BRIEF} value={brief} onChange={(e) => setBrief(e.target.value)} />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="est-hours">{b.estHours}</Label>
            <select
              id="est-hours"
              value={hours}
              onChange={(e) => setHours(Number(e.target.value))}
              className="h-9 rounded-md border border-input bg-background px-2 text-sm"
            >
              {DEADLINE_HOURS.map((h) => (
                <option key={h} value={h}>
                  {h === 24 ? b.estHours24 : h === 72 ? b.estHours72 : b.estHours168}
                </option>
              ))}
            </select>
          </div>
          <Button type="submit" disabled={ask.isPending || !canAskEstimate(brief, hours)}>
            {b.estAsk}
          </Button>
          {ask.isError ? (
            <p role="alert" className="text-sm text-destructive">
              {toApiError(ask.error).message || b.failed}
            </p>
          ) : null}
        </form>
      )}
      {user ? (
        <Link to="/client/squad" className="block text-sm underline">
          {buyingFor(locale).sqTitle}
        </Link>
      ) : null}
      {requestId ? (
        <Button size="sm" variant="ghost" onClick={() => void client.invalidateQueries({ queryKey: ["buying", "estimate"] })}>
          ↻
        </Button>
      ) : null}
    </Panel>
  );
}

function EstimateForm({ requestId }: { requestId: string }) {
  const { locale } = useI18n();
  const b = buyingFor(locale);
  const [amount, setAmount] = useState("");
  const [days, setDays] = useState("");
  const [notes, setNotes] = useState("");
  const client = useQueryClient();
  const send = useMutation({
    mutationFn: () => buyingService.sendEstimate(requestId, amount, Number(days), notes),
    onSuccess: () => void client.invalidateQueries({ queryKey: ["buying", "invited"] }),
  });
  return (
    <form
      className="grid gap-3 sm:grid-cols-3"
      onSubmit={(e) => {
        e.preventDefault();
        if (canSendEstimate(amount, days)) send.mutate();
      }}
    >
      <div className="space-y-1.5">
        <Label htmlFor={`ea-${requestId}`}>{b.estAmount}</Label>
        <Input id={`ea-${requestId}`} dir="ltr" inputMode="decimal" value={amount} onChange={(e) => setAmount(e.target.value)} />
      </div>
      <div className="space-y-1.5">
        <Label htmlFor={`ed-${requestId}`}>{b.estDays}</Label>
        <Input id={`ed-${requestId}`} dir="ltr" inputMode="numeric" value={days} onChange={(e) => setDays(e.target.value)} />
      </div>
      <div className="space-y-1.5 sm:col-span-3">
        <Label htmlFor={`en-${requestId}`}>{b.estNotes}</Label>
        <Textarea id={`en-${requestId}`} rows={2} maxLength={1000} value={notes} onChange={(e) => setNotes(e.target.value)} />
      </div>
      <div className="sm:col-span-3">
        <Button type="submit" size="sm" disabled={!canSendEstimate(amount, days) || send.isPending || send.isSuccess}>
          {b.estSend}
        </Button>
        {send.isSuccess ? <span role="status" className="ms-3 text-sm text-success">{b.estSent}</span> : null}
        {send.isError ? (
          <span role="alert" className="ms-3 text-sm text-destructive">
            {toApiError(send.error).message || b.failed}
          </span>
        ) : null}
      </div>
    </form>
  );
}

export function InvitedEstimates() {
  const { locale, formatDate } = useI18n();
  const b = buyingFor(locale);
  const list = useQuery({
    queryKey: ["buying", "invited"],
    queryFn: buyingService.invited,
    enabled: !IS_MOCK_TRANSPORT,
  });
  const rows = list.data?.results ?? [];
  return (
    <section className="space-y-3" aria-labelledby="inv-est">
      <h2 id="inv-est" className="text-lg font-semibold">
        {b.estInvitedTitle}
      </h2>
      {rows.length === 0 ? <p className="text-sm text-muted-foreground">{b.estNoInvites}</p> : null}
      {rows.map((r) => (
        <Panel key={r.id} className="space-y-3">
          <p className="text-sm">
            <bdi dir="auto">{r.brief}</bdi> · <bdi>{formatDate(r.deadline)}</bdi>
          </p>
          <EstimateForm requestId={r.id} />
        </Panel>
      ))}
    </section>
  );
}
