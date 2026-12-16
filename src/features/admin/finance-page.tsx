/**
 * Admin finance console (Spec 12, task 3). Read views: refunds, approvals, payout batches,
 * reconciliation mismatches, payment intents, orders and the ledger (read-only).
 * Money actions never run on one person's click:
 *  - a refund execution is a REQUEST; a different staff member approves it in "Approvals";
 *  - a payout batch is approved by someone other than the one who drafted it.
 * Each action asks for a written reason and a fresh step-up (the transport shows the prompt).
 */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { toast } from "@/lib/toast";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useAdminT, type AdminMessageKey } from "@/i18n/admin";
import { useI18n } from "@/i18n/provider";
import { useSession } from "@/hooks/use-session";
import {
  staffControl,
  type FinApproval,
  type FinBatch,
  type FinRefund,
} from "@/services/staff-control";

import { ActionButton, DataList, RowActions } from "./control-kit";
import { Heading, LiveOnly, ReasonDialog, codeLabel, failToast } from "./users-pages";

const TABS = [
  "refunds",
  "approvals",
  "batches",
  "mismatches",
  "intents",
  "orders",
  "ledger",
] as const;
type Tab = (typeof TABS)[number];

function Money({ amount, currency }: { amount: string; currency: string }) {
  const { locale } = useI18n();
  const n = Number(amount);
  // Exact amount with the currency code; never rounded to whole units.
  const text = Number.isFinite(n)
    ? new Intl.NumberFormat(locale === "ar" ? "ar-EG" : "en-US", {
        style: "currency",
        currency,
        currencyDisplay: "code",
      }).format(n)
    : amount;
  return <bdi dir="ltr">{text}</bdi>;
}

function useWhen() {
  const { formatDate } = useI18n();
  return (iso: string | null) => (iso ? <bdi>{formatDate(iso)}</bdi> : "—");
}

type Pending = {
  title: AdminMessageKey;
  run: (reason: string) => Promise<unknown>;
  done: AdminMessageKey;
};

function useReasonAction() {
  const t = useAdminT();
  const client = useQueryClient();
  const [pending, setPending] = useState<Pending | null>(null);
  const mutation = useMutation({
    mutationFn: (reason: string) => pending!.run(reason),
    onSuccess: () => {
      toast.success(t(pending!.done));
      setPending(null);
      void client.invalidateQueries({ queryKey: ["admin"] });
    },
    onError: (error) => failToast(t, error),
  });
  const dialog = (
    <ReasonDialog
      open={pending !== null}
      onOpenChange={(open) => !open && setPending(null)}
      title={pending ? t(pending.title) : ""}
      description={t("admin.ctl.fin.reason.lead")}
      label={t("admin.ctl.fin.reason")}
      confirmLabel={t("admin.ctl.fin.confirm")}
      pending={mutation.isPending}
      onConfirm={(reason) => mutation.mutate(reason)}
    />
  );
  return { ask: setPending, dialog };
}

function Refunds() {
  const t = useAdminT();
  const when = useWhen();
  const { ask, dialog } = useReasonAction();
  return (
    <>
      <DataList<FinRefund>
        id="fin-refunds"
        fetcher={staffControl.refunds}
        statuses={["requested", "approved", "partial", "refunded", "rejected", "failed"]}
        statusPrefix="admin.ctl.fin.refund"
        columns={[
          {
            header: "admin.ctl.fin.col.ref",
            cell: (r) => <bdi dir="ltr">{r.order_reference || r.uuid.slice(0, 8)}</bdi>,
          },
          {
            header: "admin.ctl.fin.col.requested",
            cell: (r) => <Money amount={r.amount_requested} currency={r.currency} />,
          },
          {
            header: "admin.ctl.fin.col.approved",
            cell: (r) => <Money amount={r.amount_approved} currency={r.currency} />,
          },
          {
            header: "admin.col.status",
            cell: (r) => codeLabel(t, "admin.ctl.fin.refund", r.status),
          },
          { header: "admin.ctl.fin.col.when", cell: (r) => when(r.created_at) },
          {
            header: "admin.ctl.fin.col.actions",
            cell: (r) =>
              r.pending_approval ? (
                <Badge variant="secondary">{t("admin.ctl.fin.waiting")}</Badge>
              ) : r.status === "approved" || r.status === "partial" ? (
                <RowActions>
                  <ActionButton
                    label={t("admin.ctl.fin.refund.request")}
                    onClick={() =>
                      ask({
                        title: "admin.ctl.fin.refund.request.title",
                        done: "admin.ctl.fin.refund.request.done",
                        run: (reason) => staffControl.requestRefundExecution(r.uuid, reason),
                      })
                    }
                  />
                </RowActions>
              ) : null,
          },
        ]}
      />
      {dialog}
    </>
  );
}

function Approvals() {
  const t = useAdminT();
  const when = useWhen();
  const { user } = useSession();
  const { ask, dialog } = useReasonAction();
  return (
    <>
      <p className="text-sm text-muted-foreground">{t("admin.ctl.fin.approvals.lead")}</p>
      <DataList<FinApproval>
        id="fin-approvals"
        fetcher={staffControl.approvals}
        statuses={["pending", "executed", "rejected"]}
        statusPrefix="admin.ctl.fin.approval"
        columns={[
          {
            header: "admin.ctl.fin.col.action",
            cell: (r) => codeLabel(t, "admin.ctl.fin.action", r.action),
          },
          {
            header: "admin.ctl.fin.col.amount",
            cell: (r) => (
              <bdi dir="ltr">
                {r.payload["amount"] ?? "—"} {r.payload["currency"] ?? ""}
              </bdi>
            ),
          },
          { header: "admin.ctl.fin.col.maker", cell: (r) => <bdi dir="ltr">{r.maker}</bdi> },
          {
            header: "admin.ctl.fin.col.checker",
            cell: (r) => (r.checker ? <bdi dir="ltr">{r.checker}</bdi> : "—"),
          },
          {
            header: "admin.col.status",
            cell: (r) => codeLabel(t, "admin.ctl.fin.approval", r.status),
          },
          { header: "admin.ctl.fin.col.when", cell: (r) => when(r.created_at) },
          {
            header: "admin.ctl.fin.col.actions",
            cell: (r) => {
              if (r.status !== "pending") return null;
              if (user?.email === r.maker) {
                return (
                  <span className="text-xs text-muted-foreground">{t("admin.ctl.fin.own")}</span>
                );
              }
              return (
                <RowActions>
                  <ActionButton
                    label={t("admin.ctl.fin.approve")}
                    onClick={() =>
                      ask({
                        title: "admin.ctl.fin.approve.title",
                        done: "admin.ctl.fin.approve.done",
                        run: (reason) => staffControl.decideApproval(r.uuid, "approve", reason),
                      })
                    }
                  />
                  <ActionButton
                    destructive
                    label={t("admin.ctl.fin.reject")}
                    onClick={() =>
                      ask({
                        title: "admin.ctl.fin.reject.title",
                        done: "admin.ctl.fin.reject.done",
                        run: (reason) => staffControl.decideApproval(r.uuid, "reject", reason),
                      })
                    }
                  />
                </RowActions>
              );
            },
          },
        ]}
      />
      {dialog}
    </>
  );
}

function download(filename: string, text: string) {
  const url = URL.createObjectURL(new Blob([text], { type: "text/csv;charset=utf-8" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

function Batches() {
  const t = useAdminT();
  const when = useWhen();
  const { user } = useSession();
  const { ask, dialog } = useReasonAction();
  const act = (b: FinBatch, kind: "approve" | "export" | "paid" | "cancel") =>
    ask({
      title: `admin.ctl.fin.batch.${kind}.title` as AdminMessageKey,
      done: `admin.ctl.fin.batch.${kind}.done` as AdminMessageKey,
      run: async (reason) => {
        const out = await staffControl.batchAction(b.uuid, kind, reason);
        if (out.csv !== undefined) download(`${b.reference}.csv`, out.csv);
        return out;
      },
    });
  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm text-muted-foreground">{t("admin.ctl.fin.batches.lead")}</p>
        <Button
          variant="outline"
          onClick={() =>
            ask({
              title: "admin.ctl.fin.batch.build.title",
              done: "admin.ctl.fin.batch.build.done",
              run: (reason) => staffControl.buildBatch(reason),
            })
          }
        >
          {t("admin.ctl.fin.batch.build")}
        </Button>
      </div>
      <DataList<FinBatch>
        id="fin-batches"
        fetcher={staffControl.batches}
        statuses={["draft", "approved", "exported", "paid", "cancelled", "processed"]}
        statusPrefix="admin.ctl.fin.batch"
        columns={[
          { header: "admin.ctl.fin.col.ref", cell: (r) => <bdi dir="ltr">{r.reference}</bdi> },
          {
            header: "admin.ctl.fin.col.amount",
            cell: (r) => <Money amount={r.total_amount} currency={r.currency} />,
          },
          { header: "admin.ctl.fin.col.items", cell: (r) => <bdi>{r.item_count}</bdi> },
          {
            header: "admin.ctl.fin.col.maker",
            cell: (r) => (r.maker ? <bdi dir="ltr">{r.maker}</bdi> : t("admin.ctl.fin.system")),
          },
          {
            header: "admin.ctl.fin.col.checker",
            cell: (r) => (r.checker ? <bdi dir="ltr">{r.checker}</bdi> : "—"),
          },
          {
            header: "admin.col.status",
            cell: (r) => codeLabel(t, "admin.ctl.fin.batch", r.status),
          },
          { header: "admin.ctl.fin.col.when", cell: (r) => when(r.created_at) },
          {
            header: "admin.ctl.fin.col.actions",
            cell: (r) => (
              <RowActions>
                {r.status === "draft" && user?.email !== r.maker ? (
                  <ActionButton
                    label={t("admin.ctl.fin.approve")}
                    onClick={() => act(r, "approve")}
                  />
                ) : null}
                {r.status === "draft" && user?.email === r.maker ? (
                  <span className="text-xs text-muted-foreground">{t("admin.ctl.fin.own")}</span>
                ) : null}
                {r.status === "approved" || r.status === "exported" ? (
                  <ActionButton
                    label={t("admin.ctl.fin.batch.act.export")}
                    onClick={() => act(r, "export")}
                  />
                ) : null}
                {r.status === "exported" ? (
                  <ActionButton
                    label={t("admin.ctl.fin.batch.act.paid")}
                    onClick={() => act(r, "paid")}
                  />
                ) : null}
                {r.status === "draft" || r.status === "approved" ? (
                  <ActionButton
                    destructive
                    label={t("admin.ctl.fin.batch.act.cancel")}
                    onClick={() => act(r, "cancel")}
                  />
                ) : null}
              </RowActions>
            ),
          },
        ]}
      />
      {dialog}
    </>
  );
}

function Mismatches() {
  const t = useAdminT();
  const when = useWhen();
  return (
    <DataList
      id="fin-mismatches"
      fetcher={staffControl.mismatches}
      statuses={["open", "investigating", "resolved"]}
      statusPrefix="admin.ctl.fin.mismatch"
      columns={[
        {
          header: "admin.ctl.fin.col.type",
          cell: (r) => codeLabel(t, "admin.ctl.fin.mismatch.type", r.mismatch_type),
        },
        {
          header: "admin.ctl.fin.col.ref",
          cell: (r) => <bdi dir="ltr">{r.payment_reference || "—"}</bdi>,
        },
        { header: "admin.ctl.fin.col.provider", cell: (r) => <bdi dir="ltr">{r.provider}</bdi> },
        { header: "admin.ctl.fin.col.detail", cell: (r) => <bdi dir="auto">{r.detail}</bdi> },
        {
          header: "admin.col.status",
          cell: (r) => codeLabel(t, "admin.ctl.fin.mismatch", r.status),
        },
        { header: "admin.ctl.fin.col.when", cell: (r) => when(r.created_at) },
      ]}
    />
  );
}

function Intents() {
  const when = useWhen();
  return (
    <DataList
      id="fin-intents"
      fetcher={staffControl.intents}
      statuses={[
        "requires_payment",
        "processing",
        "succeeded",
        "failed",
        "needs_review",
        "refunded",
      ]}
      columns={[
        { header: "admin.ctl.fin.col.ref", cell: (r) => <bdi dir="ltr">{r.reference}</bdi> },
        { header: "admin.ctl.fin.col.provider", cell: (r) => <bdi dir="ltr">{r.gateway}</bdi> },
        {
          header: "admin.ctl.fin.col.amount",
          cell: (r) => <Money amount={r.amount} currency={r.currency} />,
        },
        { header: "admin.col.status", cell: (r) => <bdi dir="ltr">{r.status}</bdi> },
        { header: "admin.ctl.fin.col.when", cell: (r) => when(r.created_at) },
      ]}
    />
  );
}

function Orders() {
  const when = useWhen();
  return (
    <DataList
      id="fin-orders"
      fetcher={staffControl.orders}
      statuses={["pending", "funded", "released", "refunded", "cancelled"]}
      columns={[
        { header: "admin.ctl.fin.col.order", cell: (r) => <bdi dir="auto">{r.engagement}</bdi> },
        {
          header: "admin.ctl.fin.col.provider",
          cell: (r) => <bdi dir="auto">{r.provider_name}</bdi>,
        },
        {
          header: "admin.ctl.fin.col.amount",
          cell: (r) => <Money amount={r.total} currency={r.currency} />,
        },
        { header: "admin.col.status", cell: (r) => <bdi dir="ltr">{r.status}</bdi> },
        { header: "admin.ctl.fin.col.when", cell: (r) => when(r.created_at) },
      ]}
    />
  );
}

function Ledger() {
  const t = useAdminT();
  const when = useWhen();
  return (
    <>
      <p className="text-sm text-muted-foreground">{t("admin.ctl.fin.ledger.lead")}</p>
      <DataList
        id="fin-ledger"
        fetcher={staffControl.ledger}
        columns={[
          { header: "admin.ctl.fin.col.ref", cell: (r) => <bdi dir="ltr">{r.reference}</bdi> },
          { header: "admin.ctl.fin.col.type", cell: (r) => <bdi dir="ltr">{r.kind}</bdi> },
          {
            header: "admin.ctl.fin.col.entries",
            cell: (r) => (
              <ul className="grid gap-0.5 text-xs">
                {r.entries.map((e, i) => (
                  <li key={i}>
                    <bdi dir="ltr">
                      {e.account}: {Number(e.debit) ? `Dr ${e.debit}` : `Cr ${e.credit}`}
                    </bdi>
                  </li>
                ))}
              </ul>
            ),
          },
          { header: "admin.ctl.fin.col.when", cell: (r) => when(r.created_at) },
        ]}
      />
    </>
  );
}

const PANELS: Record<Tab, () => React.JSX.Element> = {
  refunds: Refunds,
  approvals: Approvals,
  batches: Batches,
  mismatches: Mismatches,
  intents: Intents,
  orders: Orders,
  ledger: Ledger,
};

export function AdminFinancePage() {
  const t = useAdminT();
  const [tab, setTab] = useState<Tab>("refunds");
  const Panel = PANELS[tab];
  return (
    <LiveOnly id="finance">
      <Heading title={t("admin.ctl.fin.title")} lead={t("admin.ctl.fin.lead")} />
      <div role="tablist" aria-label={t("admin.ctl.fin.tabs")} className="flex flex-wrap gap-2">
        {TABS.map((id) => (
          <Button
            key={id}
            role="tab"
            aria-selected={id === tab}
            variant={id === tab ? "default" : "outline"}
            size="sm"
            onClick={() => setTab(id)}
          >
            {t(`admin.ctl.fin.tab.${id}` as AdminMessageKey)}
          </Button>
        ))}
      </div>
      <Panel />
    </LiveOnly>
  );
}
