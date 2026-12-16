/**
 * Consultations (Spec 11 task 5): the sessions I booked, the sessions booked with me, the written
 * recap, how each was metered and billed, and for experts: publish a time slot and finish a call
 * (notes; per-minute sessions are billed for the minutes the call measured, or typed minutes when no
 * call ran, and the rest is refunded). A booking stays "waiting for payment" until the client pays
 * it with the pay button, which calls the pay endpoint; the amount is the server's price.
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Panel } from "@/design-system/primitives";
import { buyingFor } from "@/i18n/buying";
import { useI18n } from "@/i18n/provider";
import { AppShell } from "@/layouts/app-shell";
import { IS_MOCK_TRANSPORT, toApiError } from "@/services/api-client";
import { buyingService, type Consultation } from "@/services/buying";

import { canCompleteConsultation, canPublishSlot, splitNotes } from "./buying-logic";

function Row({ c, expert }: { c: Consultation; expert: boolean }) {
  const { locale, formatMoney } = useI18n();
  const b = buyingFor(locale);
  const client = useQueryClient();
  const [minutes, setMinutes] = useState("");
  const [notes, setNotes] = useState("");
  const refresh = () => void client.invalidateQueries({ queryKey: ["buying", "consultations"] });
  const cancel = useMutation({ mutationFn: () => buyingService.cancelConsultation(c.reference), onSuccess: refresh });
  const pay = useMutation({ mutationFn: () => buyingService.payConsultation(c.reference), onSuccess: refresh });
  const complete = useMutation({
    mutationFn: () =>
      buyingService.completeConsultation(c.reference, minutes.trim() === "" ? undefined : Number(minutes), splitNotes(notes)),
    onSuccess: refresh,
  });
  const money = (v: string) => formatMoney(Number(v), c.price.currency);
  return (
    <Panel className="space-y-2 text-sm">
      <p className="font-medium">
        <bdi dir="auto">{c.expertName}</bdi> · <bdi dir="auto">{c.consultationType}</bdi> ·{" "}
        <bdi>{c.durationMinutes}</bdi>
      </p>
      <p className="text-muted-foreground">
        <bdi>{c.date}</bdi> <bdi>{c.time}</bdi> · {c.metering === "per_minute" ? b.conPerMinute : b.conPerSlot} ·{" "}
        <bdi>{money(c.price.amount)}</bdi>
      </p>
      {c.status === "pending_payment" ? <p role="status">{b.conWaitingPay}</p> : null}
      {c.minutesSource === "call" ? <p>{b.conMeasured}</p> : null}
      {c.billed !== null ? (
        <p>
          {b.conBilled}: <bdi>{money(c.billed)}</bdi>
          {c.refund && Number(c.refund) > 0 ? (
            <>
              {" "}
              · {b.conRefund}: <bdi>{money(c.refund)}</bdi>
            </>
          ) : null}
        </p>
      ) : null}
      <div className="flex flex-wrap gap-2">
        {c.status === "completed" ? (
          <Button asChild size="sm" variant="outline">
            <Link to="/consultation-outcome/$reference" params={{ reference: c.reference }}>
              {b.conRecap}
            </Link>
          </Button>
        ) : null}
        {!expert && c.status === "pending_payment" ? (
          <Button size="sm" disabled={pay.isPending} onClick={() => pay.mutate()}>
            {b.conPay}
          </Button>
        ) : null}
        {!expert && (c.status === "pending_payment" || c.status === "confirmed") ? (
          <Button size="sm" variant="outline" disabled={cancel.isPending} onClick={() => cancel.mutate()}>
            {b.conCancel}
          </Button>
        ) : null}
      </div>
      {expert && c.status === "confirmed" ? (
        <form
          className="grid gap-2 sm:grid-cols-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (canCompleteConsultation(minutes)) complete.mutate();
          }}
        >
          <div className="space-y-1.5">
            <Label htmlFor={`m-${c.reference}`}>{b.conMinutes}</Label>
            <Input id={`m-${c.reference}`} dir="ltr" inputMode="numeric" value={minutes} onChange={(e) => setMinutes(e.target.value)} />
          </div>
          <div className="space-y-1.5 sm:col-span-2">
            <Label htmlFor={`n-${c.reference}`}>{b.conNotesLabel}</Label>
            <Textarea id={`n-${c.reference}`} rows={3} value={notes} onChange={(e) => setNotes(e.target.value)} />
          </div>
          <div className="sm:col-span-2">
            <Button type="submit" size="sm" disabled={!canCompleteConsultation(minutes) || complete.isPending}>
              {b.conComplete}
            </Button>
            {complete.isSuccess ? <span role="status" className="ms-3 text-success">{b.conDone}</span> : null}
          </div>
        </form>
      ) : null}
      {(cancel.error ?? complete.error ?? pay.error) ? (
        <p role="alert" className="text-destructive">
          {toApiError(cancel.error ?? complete.error ?? pay.error).message || b.failed}
        </p>
      ) : null}
    </Panel>
  );
}

function SlotForm({ experts }: { experts: { id: string; name: string }[] }) {
  const { locale } = useI18n();
  const b = buyingFor(locale);
  const [expertId, setExpertId] = useState(experts[0]?.id ?? "");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const publish = useMutation({
    mutationFn: () => buyingService.publishSlot(expertId, new Date(start).toISOString(), new Date(end).toISOString()),
  });
  return (
    <Panel className="space-y-3">
      <h3 className="font-semibold">{b.conSlotTitle}</h3>
      <form
        className="grid gap-3 sm:grid-cols-3"
        onSubmit={(e) => {
          e.preventDefault();
          if (expertId && canPublishSlot(start, end)) publish.mutate();
        }}
      >
        <div className="space-y-1.5">
          <Label htmlFor="slot-expert">{b.conSlotExpert}</Label>
          <select id="slot-expert" value={expertId} onChange={(e) => setExpertId(e.target.value)} className="h-9 w-full rounded-md border border-input bg-background px-2 text-sm">
            {experts.map((x) => (
              <option key={x.id} value={x.id}>
                {x.name}
              </option>
            ))}
          </select>
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="slot-start">{b.conSlotStart}</Label>
          <Input id="slot-start" type="datetime-local" dir="ltr" value={start} onChange={(e) => setStart(e.target.value)} />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="slot-end">{b.conSlotEnd}</Label>
          <Input id="slot-end" type="datetime-local" dir="ltr" value={end} onChange={(e) => setEnd(e.target.value)} />
        </div>
        <div className="sm:col-span-3">
          <Button type="submit" size="sm" disabled={!expertId || !canPublishSlot(start, end) || publish.isPending}>
            {b.conSlotAdd}
          </Button>
          {publish.isSuccess ? <span role="status" className="ms-3 text-sm text-success">{b.conSlotDone}</span> : null}
          {publish.isError ? (
            <span role="alert" className="ms-3 text-sm text-destructive">
              {toApiError(publish.error).message || b.failed}
            </span>
          ) : null}
        </div>
      </form>
    </Panel>
  );
}

export function ConsultationsPage() {
  const { locale } = useI18n();
  const b = buyingFor(locale);
  const list = useQuery({
    queryKey: ["buying", "consultations"],
    queryFn: buyingService.consultations,
    enabled: !IS_MOCK_TRANSPORT,
  });
  const data = list.data;
  return (
    <AppShell title={b.conTitle} description={b.conLead}>
      <div className="space-y-6">
        <section className="space-y-3">
          <h2 className="text-lg font-semibold">{b.conMine}</h2>
          {(data?.asClient ?? []).map((c) => (
            <Row key={c.reference} c={c} expert={false} />
          ))}
          {data && data.asClient.length === 0 ? <p className="text-sm text-muted-foreground">{b.conNone}</p> : null}
        </section>
        {data && data.experts.length > 0 ? (
          <section className="space-y-3">
            <h2 className="text-lg font-semibold">{b.conRun}</h2>
            <SlotForm experts={data.experts} />
            {data.asExpert.map((c) => (
              <Row key={c.reference} c={c} expert />
            ))}
            {data.asExpert.length === 0 ? <p className="text-sm text-muted-foreground">{b.conNone}</p> : null}
          </section>
        ) : null}
      </div>
    </AppShell>
  );
}
