/**
 * Admin support inbox (Spec 12, task 9) over SupportTicket. Every ticket shows two SLA timers
 * (first reply, resolution) with their state: on track, due soon, breached or met. The state
 * is worked out on the server from stored due times; the page only displays it.
 * A reply is visible to the customer and shows as "USAM Support", not the staff e-mail.
 */
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { toast } from "@/lib/toast";

import { AsyncState, InlineLoading } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Label } from "@/components/ui/label";
import { DataTable } from "@/components/ui/data-table";
import { Textarea } from "@/components/ui/textarea";
import { useAdminT } from "@/i18n/admin";
import { useI18n } from "@/i18n/provider";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import { staffControl, type SlaState, type SupportTicketRow } from "@/services/staff-control";

import {
  Heading,
  ListFrame,
  LiveOnly,
  PAGE_SIZE,
  Pager,
  codeLabel,
  failToast,
} from "./users-pages";

function Sla({ state, due }: { state: SlaState; due: string | null }) {
  const t = useAdminT();
  const { formatDate } = useI18n();
  if (!state) return <span className="text-xs text-muted-foreground">—</span>;
  const bad = state === "breached";
  return (
    <span className="grid gap-0.5">
      <Badge variant={bad ? "destructive" : state === "due_soon" ? "default" : "secondary"}>
        {codeLabel(t, "admin.ctl.sup.sla", state)}
      </Badge>
      {due ? (
        <span className="text-xs text-muted-foreground">
          {t("admin.ctl.sup.due")} <bdi>{formatDate(due)}</bdi>
        </span>
      ) : null}
    </span>
  );
}

const STATUSES = ["open", "pending", "resolved", "closed"] as const;
const PRIORITIES = ["low", "normal", "high", "urgent"] as const;

function TicketDialog({ uuid, onClose }: { uuid: string | null; onClose: () => void }) {
  const t = useAdminT();
  const { formatDate } = useI18n();
  const client = useQueryClient();
  const [body, setBody] = useState("");
  const detail = useQuery({
    queryKey: ["admin", "ticket", uuid],
    queryFn: () => staffControl.ticket(uuid!),
    enabled: !!uuid,
  });
  const run = useMutation({
    mutationFn: (v: {
      act: "reply" | "assign" | "status" | "priority";
      body: Record<string, unknown>;
    }) => staffControl.ticketAct(uuid!, v.act, v.body),
    onSuccess: (_d, v) => {
      toast.success(t("admin.ctl.sup.done"));
      if (v.act === "reply") setBody("");
      void client.invalidateQueries({ queryKey: ["admin", "ticket", uuid] });
      void client.invalidateQueries({ queryKey: ["admin", "tickets"] });
    },
    onError: (error) => failToast(t, error),
  });
  const send = (e: FormEvent) => {
    e.preventDefault();
    if (body.trim()) run.mutate({ act: "reply", body: { body: body.trim() } });
  };
  return (
    <Dialog open={!!uuid} onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle>
            <bdi dir="auto">{detail.data?.subject ?? ""}</bdi>
          </DialogTitle>
          <DialogDescription>
            <bdi dir="ltr">{detail.data?.customer ?? ""}</bdi>
          </DialogDescription>
        </DialogHeader>
        <AsyncState query={detail} skeleton={<InlineLoading label={t("admin.table.loading")} />}>
          {(tk) => (
            <div className="grid gap-4 text-sm">
              <div className="flex flex-wrap gap-3">
                <div className="grid gap-1">
                  <Label htmlFor="tk-status">{t("admin.col.status")}</Label>
                  <select
                    id="tk-status"
                    value={tk.status}
                    onChange={(e) =>
                      run.mutate({ act: "status", body: { status: e.target.value } })
                    }
                    className="h-9 rounded-md border border-input bg-background px-2"
                  >
                    {STATUSES.map((s) => (
                      <option key={s} value={s}>
                        {codeLabel(t, "admin.ctl.sup.status", s)}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="grid gap-1">
                  <Label htmlFor="tk-priority">{t("admin.ctl.sup.priority")}</Label>
                  <select
                    id="tk-priority"
                    value={tk.priority}
                    onChange={(e) =>
                      run.mutate({ act: "priority", body: { priority: e.target.value } })
                    }
                    className="h-9 rounded-md border border-input bg-background px-2"
                  >
                    {PRIORITIES.map((p) => (
                      <option key={p} value={p}>
                        {codeLabel(t, "admin.ctl.sup.priority", p)}
                      </option>
                    ))}
                  </select>
                </div>
                <Button
                  variant="outline"
                  className="self-end"
                  onClick={() => run.mutate({ act: "assign", body: { assign: !tk.assignee } })}
                >
                  {tk.assignee ? t("admin.ctl.sup.unassign") : t("admin.ctl.sup.assign")}
                </Button>
              </div>
              <div className="flex flex-wrap gap-6">
                <div>
                  <p className="text-xs text-muted-foreground">{t("admin.ctl.sup.sla.first")}</p>
                  <Sla state={tk.sla.firstResponse} due={tk.sla.firstResponseDueAt} />
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">{t("admin.ctl.sup.sla.resolve")}</p>
                  <Sla state={tk.sla.resolution} due={tk.sla.resolutionDueAt} />
                </div>
              </div>
              <ol
                className="grid max-h-64 gap-2 overflow-y-auto"
                aria-label={t("admin.ctl.sup.thread")}
              >
                {tk.messages.map((m) => (
                  <li key={m.id} className="rounded-lg border border-border p-3">
                    <p className="text-xs text-muted-foreground">
                      <bdi dir="auto">{m.author}</bdi> · <bdi>{formatDate(m.at)}</bdi>
                    </p>
                    <p className="whitespace-pre-wrap">
                      <bdi dir="auto">{m.body}</bdi>
                    </p>
                  </li>
                ))}
              </ol>
              <form className="grid gap-2" onSubmit={send}>
                <Label htmlFor="tk-reply">{t("admin.ctl.sup.reply")}</Label>
                <Textarea
                  id="tk-reply"
                  value={body}
                  maxLength={5000}
                  onChange={(e) => setBody(e.target.value)}
                />
                <p className="text-xs text-muted-foreground">{t("admin.ctl.sup.reply.hint")}</p>
                <div>
                  <Button type="submit" disabled={!body.trim() || run.isPending}>
                    {t("admin.ctl.sup.send")}
                  </Button>
                </div>
              </form>
            </div>
          )}
        </AsyncState>
      </DialogContent>
    </Dialog>
  );
}

export function AdminSupportPage() {
  const t = useAdminT();
  const [page, setPage] = useState(1);
  const [filter, setFilter] = useState<"active" | "mine" | "breached" | "all">("active");
  const [open, setOpen] = useState<string | null>(null);
  const q: Record<string, string> =
    filter === "active"
      ? { status: "active" }
      : filter === "mine"
        ? { mine: "true", status: "active" }
        : filter === "breached"
          ? { sla: "breached" }
          : {};
  const query = useQuery({
    queryKey: ["admin", "tickets", page, filter],
    queryFn: () => staffControl.tickets({ page, page_size: PAGE_SIZE, ...q }),
    enabled: !IS_MOCK_TRANSPORT,
    placeholderData: keepPreviousData,
  });
  return (
    <LiveOnly id="support">
      <Heading title={t("admin.ctl.sup.title")} lead={t("admin.ctl.sup.lead")} />
      <div role="tablist" aria-label={t("admin.ctl.sup.filters")} className="flex flex-wrap gap-2">
        {(["active", "mine", "breached", "all"] as const).map((f) => (
          <Button
            key={f}
            role="tab"
            aria-selected={f === filter}
            size="sm"
            variant={f === filter ? "default" : "outline"}
            onClick={() => {
              setFilter(f);
              setPage(1);
            }}
          >
            {codeLabel(t, "admin.ctl.sup.filter", f)}
          </Button>
        ))}
      </div>
      <ListFrame<SupportTicketRow> query={query}>
        {(rows, count) => (
          <>
            <DataTable
              bare
              testId="admin-tickets-table"
              caption={t("admin.ctl.sup.title")}
              rows={rows}
              rowId={(r) => String(r.uuid)}
              columns={[
              {
                id: "c0",
                header: t("admin.ctl.sup.col.subject"),
                cell: (r) => (
                  <>
                    <Button variant="link" className="h-auto p-0" onClick={() => setOpen(r.uuid)}>
                      <bdi dir="auto">{r.subject || r.uuid.slice(0, 8)}</bdi>
                    </Button>
                  </>
                ),
              },
              {
                id: "c1",
                header: t("admin.ctl.sup.col.customer"),
                cell: (r) => (
                  <>
                    <bdi dir="ltr">{r.customer}</bdi>
                  </>
                ),
              },
              {
                id: "c2",
                header: t("admin.ctl.sup.priority"),
                cell: (r) => (
                  <>
                    {codeLabel(t, "admin.ctl.sup.priority", r.priority)}
                  </>
                ),
              },
              {
                id: "c3",
                header: t("admin.col.status"),
                cell: (r) => (
                  <>
                    {codeLabel(t, "admin.ctl.sup.status", r.status)}
                  </>
                ),
              },
              {
                id: "c4",
                header: t("admin.ctl.sup.sla.first"),
                cell: (r) => (
                  <>
                    <Sla state={r.sla.firstResponse} due={r.sla.firstResponseDueAt} />
                  </>
                ),
              },
              {
                id: "c5",
                header: t("admin.ctl.sup.sla.resolve"),
                cell: (r) => (
                  <>
                    <Sla state={r.sla.resolution} due={r.sla.resolutionDueAt} />
                  </>
                ),
              },
              ]}
            />
            <Pager page={page} count={count} onPage={setPage} />
          </>
        )}
      </ListFrame>
      <TicketDialog uuid={open} onClose={() => setOpen(null)} />
    </LiveOnly>
  );
}
