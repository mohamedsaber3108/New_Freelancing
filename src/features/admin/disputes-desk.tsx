/**
 * Dispute Desk (Spec 09 task 8). Queue from /staff/disputes, sorted by the server: open disputes
 * first, then the soonest stage deadline. Each row shows an SLA state. The detail panel shows the
 * timeline, evidence, splits the parties offered, decisions, and a neutral summary built by
 * `dispute.summarise` (a rule-based baseline; an AI refinement only when staff switch it on).
 *
 * Money: a mediator proposes a decision (refund to the client, the rest to the provider). A second
 * staff member approves it. Both steps need a fresh step-up; the transport asks for the password.
 * The amounts the server moves come from the milestone on the server, never from this form.
 */
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { toast } from "sonner";

import { AsyncState, EmptyState, InlineLoading } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Textarea } from "@/components/ui/textarea";
import { useAdminT } from "@/i18n/admin";
import { useI18n } from "@/i18n/provider";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import {
  staffTrustService,
  type StaffDisputeDetail,
  type StaffDisputeRow,
  type StaffSla,
} from "@/services/trust";

import {
  Heading,
  ListFrame,
  LiveOnly,
  PAGE_SIZE,
  Pager,
  ReasonDialog,
  codeLabel,
  failToast,
} from "./users-pages";

type T = ReturnType<typeof useAdminT>;

function SlaBadge({ sla }: { sla: StaffSla }) {
  const t = useAdminT();
  const { formatNumber } = useI18n();
  const variant =
    sla.state === "overdue" ? "destructive" : sla.state === "due_soon" ? "default" : "secondary";
  const hours = sla.hoursLeft === null ? null : formatNumber(Math.round(Math.abs(sla.hoursLeft)));
  return (
    <Badge variant={variant}>
      {codeLabel(t, "admin.disputes.sla", sla.state)}
      {hours !== null && sla.state !== "closed" ? (
        <bdi className="ms-1">
          {sla.state === "overdue"
            ? t("admin.disputes.sla.hoursAgo").replace("{n}", hours)
            : t("admin.disputes.sla.hoursLeft").replace("{n}", hours)}
        </bdi>
      ) : null}
    </Badge>
  );
}

function Queue({ selected, onSelect }: { selected: string | null; onSelect: (id: string) => void }) {
  const t = useAdminT();
  const { formatDate } = useI18n();
  const [page, setPage] = useState(1);
  const query = useQuery({
    queryKey: ["admin", "disputes", page],
    queryFn: () => staffTrustService.disputes({ page, page_size: PAGE_SIZE }),
    enabled: !IS_MOCK_TRANSPORT,
    placeholderData: keepPreviousData,
  });
  return (
    <ListFrame<StaffDisputeRow>
      query={query}
      empty={
        <EmptyState title={t("admin.disputes.empty.title")} body={t("admin.disputes.empty.body")} />
      }
    >
      {(rows, count) => (
        <>
          <Table data-testid="admin-disputes-table">
            <TableHeader>
              <TableRow>
                <TableHead scope="col">{t("admin.disputes.col.project")}</TableHead>
                <TableHead scope="col">{t("admin.disputes.col.stage")}</TableHead>
                <TableHead scope="col">{t("admin.disputes.col.reason")}</TableHead>
                <TableHead scope="col">{t("admin.disputes.col.amount")}</TableHead>
                <TableHead scope="col">{t("admin.disputes.col.sla")}</TableHead>
                <TableHead scope="col">{t("admin.disputes.col.opened")}</TableHead>
                <TableHead scope="col">
                  <span className="sr-only">{t("admin.col.actions")}</span>
                </TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {rows.map((d) => (
                <TableRow key={d.uuid} data-state={selected === d.uuid ? "selected" : undefined}>
                  <TableCell>
                    <bdi dir="auto">{d.project_label}</bdi>
                  </TableCell>
                  <TableCell>{codeLabel(t, "admin.disputes.status", d.status)}</TableCell>
                  <TableCell>{codeLabel(t, "admin.disputes.reasonCode", d.reason_code)}</TableCell>
                  <TableCell>
                    <bdi dir="ltr">{d.amount}</bdi>
                  </TableCell>
                  <TableCell>
                    <SlaBadge sla={d.sla} />
                  </TableCell>
                  <TableCell>
                    <bdi>{formatDate(d.created_at)}</bdi>
                  </TableCell>
                  <TableCell>
                    <Button variant="outline" size="sm" onClick={() => onSelect(d.uuid)}>
                      {t("admin.disputes.open")}
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          <Pager page={page} count={count} onPage={setPage} />
        </>
      )}
    </ListFrame>
  );
}

function Position({ title, supported, unsupported }: { title: string; supported: string[]; unsupported: string[] }) {
  const t = useAdminT();
  return (
    <div className="grid gap-1 rounded-md border p-3">
      <p className="font-medium">{title}</p>
      <p className="text-xs text-muted-foreground">{t("admin.disputes.summary.supported")}</p>
      <ul className="list-disc ps-5">
        {supported.map((c) => (
          <li key={c}>
            <bdi dir="auto">{c}</bdi>
          </li>
        ))}
      </ul>
      <p className="text-xs text-muted-foreground">{t("admin.disputes.summary.unsupported")}</p>
      <ul className="list-disc ps-5">
        {unsupported.map((c) => (
          <li key={c}>
            <bdi dir="auto">{c}</bdi>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Summary({ id }: { id: string }) {
  const t = useAdminT();
  const run = useMutation({
    mutationFn: () => staffTrustService.summary(id),
    onError: (error) => failToast(t, error),
  });
  const s = run.data?.baseline;
  return (
    <section className="grid gap-2" aria-labelledby="admin-dispute-summary">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 id="admin-dispute-summary" className="font-semibold">
          {t("admin.disputes.summary.title")}
        </h3>
        <Button size="sm" variant="outline" disabled={run.isPending} onClick={() => run.mutate()}>
          {run.isPending ? t("admin.action.working") : t("admin.disputes.summary.run")}
        </Button>
      </div>
      <p className="text-xs text-muted-foreground">{t("admin.disputes.summary.lead")}</p>
      {s ? (
        <div className="grid gap-3 text-sm md:grid-cols-2">
          <Position
            title={t("admin.disputes.summary.client_position")}
            supported={s.client_position.supported}
            unsupported={s.client_position.unsupported}
          />
          <Position
            title={t("admin.disputes.summary.provider_position")}
            supported={s.provider_position.supported}
            unsupported={s.provider_position.unsupported}
          />
          <div className="grid gap-1 rounded-md border p-3 md:col-span-2">
            <p className="font-medium">{t("admin.disputes.summary.questions")}</p>
            {s.open_questions.length ? (
              <ul className="list-disc ps-5">
                {s.open_questions.map((q) => (
                  <li key={q}>
                    <bdi dir="auto">{q}</bdi>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-muted-foreground">{t("admin.disputes.summary.none")}</p>
            )}
          </div>
        </div>
      ) : null}
    </section>
  );
}

function Approval({ d, t, done }: { d: StaffDisputeDetail; t: T; done: () => void }) {
  const [approving, setApproving] = useState<boolean | null>(null);
  const approve = useMutation({
    mutationFn: (reason: string) =>
      staffTrustService.approveDecision(d.uuid, approving === true, reason),
    onSuccess: () => {
      toast.success(t("admin.disputes.approval.done"));
      setApproving(null);
      done();
    },
    onError: (error) => failToast(t, error),
  });
  const pending = d.decisions.find((x) => x.status === "pending_approval");
  return (
    <div className="grid gap-2">
      <p className="text-sm">
        {t("admin.disputes.approval.lead")} <bdi dir="ltr">{pending?.refund_amount}</bdi>
      </p>
      <p className="text-sm text-muted-foreground">
        <bdi dir="auto">{pending?.rationale}</bdi>
      </p>
      <div className="flex flex-wrap gap-2">
        <Button onClick={() => setApproving(true)}>{t("admin.disputes.approval.approve")}</Button>
        <Button variant="outline" onClick={() => setApproving(false)}>
          {t("admin.disputes.approval.reject")}
        </Button>
      </div>
      <ReasonDialog
        open={approving !== null}
        onOpenChange={(open) => !open && setApproving(null)}
        title={t("admin.disputes.approval.title")}
        description={t("admin.disputes.approval.body")}
        label={t("admin.disputes.approval.reason")}
        confirmLabel={t("admin.action.confirm")}
        destructive={approving === false}
        pending={approve.isPending}
        onConfirm={(reason) => approve.mutate(reason)}
      />
    </div>
  );
}

function DecisionForm({ d, t }: { d: StaffDisputeDetail; t: T }) {
  const client = useQueryClient();
  const [refund, setRefund] = useState("");
  const [rationale, setRationale] = useState("");
  const done = () => {
    void client.invalidateQueries({ queryKey: ["admin", "disputes"] });
    void client.invalidateQueries({ queryKey: ["admin", "dispute", d.uuid] });
  };
  const mediation = useMutation({
    mutationFn: () => staffTrustService.startMediation(d.uuid),
    onSuccess: () => {
      toast.success(t("admin.disputes.mediation.done"));
      done();
    },
    onError: (error) => failToast(t, error),
  });
  const propose = useMutation({
    mutationFn: () => staffTrustService.proposeDecision(d.uuid, refund.trim(), rationale.trim()),
    onSuccess: (r) => {
      toast.success(
        r.dispute === "resolved"
          ? t("admin.disputes.decision.executed")
          : t("admin.disputes.decision.sent"),
      );
      setRefund("");
      setRationale("");
      done();
    },
    onError: (error) => failToast(t, error),
  });

  if (d.status === "open" || d.status === "evidence") {
    return (
      <Button onClick={() => mediation.mutate()} disabled={mediation.isPending}>
        {mediation.isPending ? t("admin.action.working") : t("admin.disputes.mediation.start")}
      </Button>
    );
  }
  if (d.status === "escalated") return <Approval d={d} t={t} done={done} />;
  if (d.status !== "mediation") return null;
  const valid = /^\d+(\.\d{1,2})?$/.test(refund.trim()) && rationale.trim().length > 0;
  return (
    <form
      className="grid gap-3"
      onSubmit={(e) => {
        e.preventDefault();
        if (valid) propose.mutate();
      }}
    >
      <h3 className="font-semibold">{t("admin.disputes.decision.title")}</h3>
      <p className="text-xs text-muted-foreground">{t("admin.disputes.decision.lead")}</p>
      <div className="grid gap-1">
        <Label htmlFor="dispute-refund">{t("admin.disputes.decision.refund")}</Label>
        <Input
          id="dispute-refund"
          inputMode="decimal"
          dir="ltr"
          value={refund}
          onChange={(e) => setRefund(e.target.value)}
          aria-describedby="dispute-refund-hint"
          required
        />
        <p id="dispute-refund-hint" className="text-xs text-muted-foreground">
          {t("admin.disputes.decision.amountOf")} <bdi dir="ltr">{d.amount}</bdi>
        </p>
      </div>
      <div className="grid gap-1">
        <Label htmlFor="dispute-rationale">{t("admin.disputes.decision.rationale")}</Label>
        <Textarea
          id="dispute-rationale"
          value={rationale}
          maxLength={4000}
          onChange={(e) => setRationale(e.target.value)}
          required
        />
      </div>
      <Button type="submit" disabled={!valid || propose.isPending}>
        {propose.isPending ? t("admin.action.working") : t("admin.disputes.decision.submit")}
      </Button>
    </form>
  );
}

function Detail({ id }: { id: string }) {
  const t = useAdminT();
  const { formatDate } = useI18n();
  const query = useQuery({
    queryKey: ["admin", "dispute", id],
    queryFn: () => staffTrustService.dispute(id),
    enabled: !IS_MOCK_TRANSPORT,
  });
  return (
    <AsyncState query={query} skeleton={<InlineLoading label={t("admin.disputes.loading")} />}>
      {(d) => (
        <article className="grid gap-5 rounded-lg border p-4" aria-labelledby="admin-dispute-detail">
          <header className="grid gap-1">
            <h2 id="admin-dispute-detail" className="text-lg font-semibold">
              <bdi dir="auto">{d.project_label}</bdi>
            </h2>
            <div className="flex flex-wrap items-center gap-2 text-sm">
              <Badge variant="outline">{codeLabel(t, "admin.disputes.status", d.status)}</Badge>
              <SlaBadge sla={d.sla} />
              <bdi dir="ltr">{d.amount}</bdi>
            </div>
            <p className="text-sm">
              <bdi dir="auto">{d.reason}</bdi>
            </p>
          </header>

          <section className="grid gap-2" aria-labelledby="admin-dispute-timeline">
            <h3 id="admin-dispute-timeline" className="font-semibold">
              {t("admin.disputes.timeline")}
            </h3>
            <ol className="grid gap-1 text-sm">
              {d.timeline.map((e) => (
                <li key={e.id}>
                  <bdi>{e.at ? formatDate(e.at) : ""}</bdi> · <bdi dir="auto">{e.title}</bdi>
                  {e.detail ? (
                    <span className="text-muted-foreground">
                      {" "}
                      · <bdi dir="auto">{e.detail}</bdi>
                    </span>
                  ) : null}
                </li>
              ))}
            </ol>
          </section>

          <section className="grid gap-2" aria-labelledby="admin-dispute-evidence">
            <h3 id="admin-dispute-evidence" className="font-semibold">
              {t("admin.disputes.evidence")}
            </h3>
            {d.evidence_items.length ? (
              <ul className="grid gap-2 text-sm">
                {d.evidence_items.map((e) => (
                  <li key={e.uuid} className="rounded-md border p-2">
                    <span className="font-medium">{codeLabel(t, "admin.disputes.side", e.side)}</span>{" "}
                    · {codeLabel(t, "admin.disputes.kind", e.kind)} · <bdi>{formatDate(e.created_at)}</bdi>
                    {e.text ? (
                      <p>
                        <bdi dir="auto">{e.text}</bdi>
                      </p>
                    ) : null}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-muted-foreground">{t("admin.disputes.evidence.none")}</p>
            )}
          </section>

          {d.proposals.length ? (
            <section className="grid gap-2" aria-labelledby="admin-dispute-proposals">
              <h3 id="admin-dispute-proposals" className="font-semibold">
                {t("admin.disputes.proposals")}
              </h3>
              <ul className="grid gap-1 text-sm">
                {d.proposals.map((p) => (
                  <li key={p.uuid}>
                    {t("admin.disputes.proposals.client")} <bdi dir="ltr">{p.amount_to_client}</bdi> ·{" "}
                    {t("admin.disputes.proposals.provider")} <bdi dir="ltr">{p.amount_to_provider}</bdi> ·{" "}
                    {codeLabel(t, "admin.disputes.proposal.status", p.status)}
                  </li>
                ))}
              </ul>
            </section>
          ) : null}

          <Summary id={d.uuid} />
          <DecisionForm d={d} t={t} />
        </article>
      )}
    </AsyncState>
  );
}

export function AdminDisputeDeskPage() {
  const t = useAdminT();
  const [selected, setSelected] = useState<string | null>(null);
  return (
    <>
      <Heading title={t("admin.disputes.title")} lead={t("admin.disputes.lead")} />
      <LiveOnly id="disputes">
        <Queue selected={selected} onSelect={setSelected} />
        {selected ? <Detail key={selected} id={selected} /> : null}
      </LiveOnly>
    </>
  );
}
