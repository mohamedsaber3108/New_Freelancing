/** Hourly contracts: the provider logs time and sends the week, the client approves or disputes. */
import { useState } from "react";

import { AsyncState, CardSkeleton, EmptyState } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Panel } from "@/design-system/primitives";
import { useEngagementMutation, useTimesheets } from "@/hooks/use-engagement";
import { useI18n } from "@/i18n/provider";
import { wsFor, type WsText } from "@/i18n/workspace";
import { engagementService, type Timesheet } from "@/services/engagement";
import { useTr } from "@/i18n/provider";

const STATUS: Record<Timesheet["status"], keyof WsText> = {
  open: "weekOpen",
  submitted: "weekSubmitted",
  approved: "weekApproved",
  disputed: "weekDisputed",
};

function LogForm({ contractId, w }: { contractId: string; w: WsText }) {
  const tr = useTr();
  const today = new Date().toISOString().slice(0, 10);
  const [date, setDate] = useState(today);
  const [minutes, setMinutes] = useState("60");
  const [description, setDescription] = useState("");
  const log = useEngagementMutation((b: { date: string; minutes: number; description: string }) =>
    engagementService.logTime(contractId, b),
  );
  return (
    <form
      className="flex flex-wrap items-end gap-2"
      onSubmit={(e) => {
        e.preventDefault();
        log.mutate(
          { date, minutes: Number(minutes), description: description.trim() },
          { onSuccess: () => setDescription("") },
        );
      }}
    >
      <label className="text-sm">
        <span className="block text-xs text-muted-foreground">{w.day}</span>
        <Input type="date" value={date} max={today} onChange={(e) => setDate(e.target.value)} required />
      </label>
      <label className="text-sm">
        <span className="block text-xs text-muted-foreground">{w.minutes}</span>
        <Input type="number" min={1} max={1440} value={minutes} onChange={(e) => setMinutes(e.target.value)} required />
      </label>
      <label className="grow text-sm">
        <span className="block text-xs text-muted-foreground">{tr(w.description)}</span>
        <Input value={description} maxLength={500} onChange={(e) => setDescription(e.target.value)} required />
      </label>
      <Button type="submit" size="sm" disabled={log.isPending}>
        {w.logTime}
      </Button>
      {log.isError ? (
        <p role="alert" className="w-full text-sm text-destructive">
          {w.failed}
        </p>
      ) : null}
    </form>
  );
}

function Sheet({ t, contractId, role, w }: { t: Timesheet; contractId: string; role: "client" | "provider"; w: WsText }) {
  const { tr, formatDate } = useI18n();
  const act = useEngagementMutation((a: { action: "submit" | "approve" | "dispute"; reason?: string }) =>
    engagementService.sheetAction(contractId, a.action, { week: t.weekStart, reason: a.reason }),
  );
  const [reason, setReason] = useState("");
  const [disputing, setDisputing] = useState(false);
  return (
    <Panel className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm font-semibold">
          {w.weekOf} {t.weekStart}
        </p>
        <Badge variant="outline">{w[STATUS[t.status]]}</Badge>
      </div>
      <ul className="text-sm">
        {t.entries.map((e) => (
          <li key={e.id}>
            {e.date} · {e.minutes} {w.minutes} · {tr(e.description)}
          </li>
        ))}
      </ul>
      <p className="text-sm">
        {w.total}: {t.totalMinutes} {w.minutes}
        {t.status !== "open" ? ` · ${w.amount}: ${t.amount}` : ""}
      </p>
      {t.autoApproveAt && t.status === "submitted" ? (
        <p className="text-xs text-muted-foreground">
          {w.autoApproveAt} {formatDate(t.autoApproveAt)}
        </p>
      ) : null}
      {t.billingStatus === "pending" ? <p className="text-xs text-muted-foreground">{w.billingPending}</p> : null}
      <div className="flex flex-wrap gap-2">
        {role === "provider" && t.status === "open" && t.totalMinutes > 0 ? (
          <Button size="sm" disabled={act.isPending} onClick={() => act.mutate({ action: "submit" })}>
            {w.submitWeek}
          </Button>
        ) : null}
        {role === "client" && t.status === "submitted" ? (
          <>
            <Button size="sm" disabled={act.isPending} onClick={() => act.mutate({ action: "approve" })}>
              {w.approveWeek}
            </Button>
            <Button size="sm" variant="outline" onClick={() => setDisputing(!disputing)}>
              {w.disputeWeek}
            </Button>
          </>
        ) : null}
      </div>
      {disputing ? (
        <div className="space-y-2">
          <label className="block text-sm" htmlFor={`dr-${t.id}`}>
            {w.disputeReason}
          </label>
          <Input id={`dr-${t.id}`} value={reason} onChange={(e) => setReason(e.target.value)} />
          <Button
            size="sm"
            variant="destructive"
            disabled={act.isPending || reason.trim().length < 10}
            onClick={() => act.mutate({ action: "dispute", reason: reason.trim() }, { onSuccess: () => setDisputing(false) })}
          >
            {w.disputeWeek}
          </Button>
        </div>
      ) : null}
      {act.isError ? (
        <p role="alert" className="text-sm text-destructive">
          {w.failed}
        </p>
      ) : null}
    </Panel>
  );
}

export function TimeTab({ contractId, role }: { contractId: string; role: "client" | "provider" }) {
  const { locale } = useI18n();
  const w = wsFor(locale);
  const q = useTimesheets(contractId);
  return (
    <div className="space-y-3">
      {role === "provider" ? (
        <Panel>
          <LogForm contractId={contractId} w={w} />
        </Panel>
      ) : null}
      <AsyncState
        query={q}
        skeleton={<CardSkeleton rows={2} />}
        isEmpty={(d) => d.results.length === 0}
        empty={<EmptyState title={w.timesheets} body={w.empty} />}
      >
        {(d) => (
          <div className="space-y-3">
            {d.results.map((t) => (
              <Sheet key={t.id} t={t} contractId={contractId} role={role} w={w} />
            ))}
          </div>
        )}
      </AsyncState>
    </div>
  );
}
