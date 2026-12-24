/** One interview in the list, with its actions and the join control (Spec 11 task 8). */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Panel } from "@/design-system/primitives";
import { CallPanel } from "@/features/calls/call-panel";
import { buyingFor } from "@/i18n/buying";
import { useI18n } from "@/i18n/provider";
import { callsEnabled } from "@/lib/calls-config";
import { toApiError } from "@/services/api-client";
import { buyingService, type Interview } from "@/services/buying";

import { interviewActions, interviewJoin, isHttps } from "./buying-logic";

export function InterviewRow({ i }: { i: Interview }) {
  const { tr, locale, formatDate } = useI18n();
  const b = buyingFor(locale);
  const client = useQueryClient();
  const [link, setLink] = useState(i.link);
  const refresh = () => void client.invalidateQueries({ queryKey: ["buying", "interviews"] });
  const pick = useMutation({ mutationFn: (n: number) => buyingService.confirmInterview(i.id, n), onSuccess: refresh });
  const decline = useMutation({ mutationFn: () => buyingService.declineInterview(i.id), onSuccess: refresh });
  const cancel = useMutation({ mutationFn: () => buyingService.cancelInterview(i.id), onSuccess: refresh });
  const save = useMutation({ mutationFn: () => buyingService.interviewLink(i.id, link.trim()), onSuccess: refresh });
  const actions = interviewActions(i);
  const join = interviewJoin(i, callsEnabled(import.meta.env as { VITE_CALLS_ENABLED?: string }));
  const label = { proposed: b.ivWaiting, confirmed: b.ivConfirmed, declined: b.ivDeclined, cancelled: b.ivCancelled }[i.status];
  const error = pick.error ?? decline.error ?? cancel.error ?? save.error;
  return (
    <Panel className="space-y-2 text-sm">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-medium">
          {b.ivWith} <bdi dir="auto">{i.myRole === "client" ? i.providerName : i.clientName}</bdi>
        </p>
        <Badge variant="secondary">{tr(label)}</Badge>
      </div>
      {i.note ? <p className="text-muted-foreground"><bdi dir="auto">{i.note}</bdi></p> : null}
      {i.status === "confirmed" && i.chosenStart ? (
        <p>
          <bdi>{formatDate(i.chosenStart)}</bdi>{" "}
          <bdi>{new Date(i.chosenStart).toLocaleTimeString(locale, { hour: "2-digit", minute: "2-digit" })}</bdi>
        </p>
      ) : null}
      {i.status === "proposed"
        ? i.slots.map((s, n) => (
            <div key={s.start} className="flex flex-wrap items-center gap-2">
              <bdi>{new Date(s.start).toLocaleString(locale)}</bdi>
              {actions.includes("pick") ? (
                <Button size="sm" disabled={pick.isPending} onClick={() => pick.mutate(n)}>
                  {b.ivPick}
                </Button>
              ) : null}
            </div>
          ))
        : null}
      {join === "call" ? <CallPanel interviewId={i.id} /> : null}
      {join === "link" || (i.link && i.status !== "confirmed") ? (
        <a href={i.link} target="_blank" rel="noopener noreferrer" className={join === "link" ? "inline-flex font-medium underline" : "underline"} data-testid={join === "link" ? "join-interview" : undefined}>
          {join === "link" ? b.ivJoin : b.ivOpenLink}
        </a>
      ) : null}
      {actions.includes("link") ? (
        <div className="flex flex-wrap items-end gap-2">
          <div className="space-y-1.5">
            <Label htmlFor={`l-${i.id}`}>{b.ivLink}</Label>
            <Input id={`l-${i.id}`} dir="ltr" value={link} onChange={(e) => setLink(e.target.value)} />
          </div>
          <Button size="sm" variant="outline" disabled={!isHttps(link) || link.trim() === "" || save.isPending} onClick={() => save.mutate()}>
            {b.ivSaveLink}
          </Button>
        </div>
      ) : null}
      <div className="flex flex-wrap gap-2">
        {actions.includes("decline") ? (
          <Button size="sm" variant="outline" disabled={decline.isPending} onClick={() => decline.mutate()}>
            {b.ivDecline}
          </Button>
        ) : null}
        {actions.includes("cancel") ? (
          <Button size="sm" variant="ghost" disabled={cancel.isPending} onClick={() => cancel.mutate()}>
            {b.ivCancel}
          </Button>
        ) : null}
      </div>
      {error ? (
        <p role="alert" className="text-destructive">
          {toApiError(error).message || b.failed}
        </p>
      ) : null}
    </Panel>
  );
}
