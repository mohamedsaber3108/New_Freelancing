/**
 * Interviews (Spec 11 task 8). No video: a time slot, a calendar entry for both people and an
 * optional https meeting link. `OfferInterviewForm` is the client side (up to three times).
 * `InterviewsPage` lists every interview of the signed-in user and lets the provider pick a time
 * or decline, and either side cancel or add the link.
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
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
import { buyingService } from "@/services/buying";

import { MAX_SLOTS, canOfferInterview, isHttps, toSlot } from "./buying-logic";
import { InterviewRow } from "./interview-row";

export function OfferInterviewForm({ providerId }: { providerId: string }) {
  const { locale } = useI18n();
  const b = buyingFor(locale);
  const client = useQueryClient();
  const [times, setTimes] = useState<string[]>([""]);
  const [minutes, setMinutes] = useState("30");
  const [link, setLink] = useState("");
  const [note, setNote] = useState("");
  const slots = times.map((t) => toSlot(t, Number(minutes))).filter((s): s is { start: string; end: string } => s !== null);
  const valid = slots.length === times.length && canOfferInterview(slots, link);
  const offer = useMutation({
    mutationFn: () => buyingService.offerInterview({ providerId, slots, link: link.trim(), note }),
    onSuccess: () => void client.invalidateQueries({ queryKey: ["buying", "interviews"] }),
  });
  if (IS_MOCK_TRANSPORT) return null;
  return (
    <Panel className="space-y-3" data-testid="offer-interview">
      <h3 className="font-semibold">{b.ivSchedule}</h3>
      <p className="text-xs text-muted-foreground">
        {b.ivLead} {b.ivUtc}
      </p>
      <form
        className="space-y-3"
        onSubmit={(e) => {
          e.preventDefault();
          if (valid) offer.mutate();
        }}
      >
        {times.map((t, i) => (
          <div key={i} className="space-y-1.5">
            <Label htmlFor={`iv-t-${i}`}>
              {b.ivSlot} {i + 1}
            </Label>
            <Input
              id={`iv-t-${i}`}
              type="datetime-local"
              dir="ltr"
              value={t}
              onChange={(e) => setTimes(times.map((x, j) => (j === i ? e.target.value : x)))}
            />
          </div>
        ))}
        {times.length < MAX_SLOTS ? (
          <Button type="button" size="sm" variant="ghost" onClick={() => setTimes([...times, ""])}>
            {b.ivAddSlot}
          </Button>
        ) : null}
        <div className="space-y-1.5">
          <Label htmlFor="iv-len">{b.ivLength}</Label>
          <Input id="iv-len" dir="ltr" inputMode="numeric" value={minutes} onChange={(e) => setMinutes(e.target.value)} className="w-24" />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="iv-link">{b.ivLink}</Label>
          <Input id="iv-link" dir="ltr" value={link} aria-invalid={!isHttps(link)} onChange={(e) => setLink(e.target.value)} />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="iv-note">{b.ivNote}</Label>
          <Textarea id="iv-note" rows={2} maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} />
        </div>
        <Button type="submit" disabled={!valid || offer.isPending}>
          {b.ivSend}
        </Button>
        {offer.isSuccess ? <p role="status" className="text-sm text-success">{b.ivSent}</p> : null}
        {offer.isError ? (
          <p role="alert" className="text-sm text-destructive">
            {toApiError(offer.error).message || b.failed}
          </p>
        ) : null}
      </form>
    </Panel>
  );
}

export function InterviewsPage() {
  const { locale } = useI18n();
  const b = buyingFor(locale);
  const list = useQuery({ queryKey: ["buying", "interviews"], queryFn: buyingService.interviews, enabled: !IS_MOCK_TRANSPORT });
  const rows = list.data?.results ?? [];
  return (
    <AppShell title={b.ivTitle} description={b.ivLead}>
      <div className="space-y-4">
        {rows.length === 0 ? <p className="text-sm text-muted-foreground">{b.ivNone}</p> : null}
        {rows.map((i) => (
          <InterviewRow key={i.id} i={i} />
        ))}
        <p className="text-xs text-muted-foreground">{b.ivUtc}</p>
      </div>
    </AppShell>
  );
}
