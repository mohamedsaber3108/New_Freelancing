/**
 * Fraud review queue (Spec 09 task 9). Two tabs over the staff API: open signals (confirm or
 * dismiss with a reason; a confirmed signal can lead to restricting the account) and risk scores
 * (clear a payout hold). A signal is a lead, never a verdict, and nothing here is automatic.
 * Confirming or dismissing needs a reason. Restricting and clearing a hold also need a fresh
 * step-up, which the HTTP transport asks for.
 */
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { toast } from "@/lib/toast";

import { EmptyState } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { DataTable } from "@/components/ui/data-table";
import { useAdminT } from "@/i18n/admin";
import { useI18n } from "@/i18n/provider";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import {
  staffFraudService,
  type StaffFraudSignal,
  type StaffRiskProfile,
} from "@/services/trust";

import { FRAUD_STATUSES, bandVariant, canClearHold, fraudActions, type FraudStatus } from "./queues";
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

type Pending =
  | { kind: "confirm" | "dismiss" | "restrict"; signal: StaffFraudSignal }
  | { kind: "clearhold"; profile: StaffRiskProfile };

function Signals({ onAct }: { onAct: (p: Pending) => void }) {
  const t = useAdminT();
  const { formatDate } = useI18n();
  const [page, setPage] = useState(1);
  const [status, setStatus] = useState<FraudStatus>("open");
  const query = useQuery({
    queryKey: ["admin", "fraud", "signals", status, page],
    queryFn: () => staffFraudService.signals({ page, page_size: PAGE_SIZE, status }),
    enabled: !IS_MOCK_TRANSPORT,
    placeholderData: keepPreviousData,
  });
  return (
    <div className="grid gap-3">
      <div className="flex flex-wrap items-center gap-2" role="group" aria-label={t("admin.fraud.filter.status")}>
        {FRAUD_STATUSES.map((s) => (
          <Button
            key={s}
            size="sm"
            variant={status === s ? "default" : "outline"}
            aria-pressed={status === s}
            onClick={() => {
              setStatus(s);
              setPage(1);
            }}
          >
            {t(`admin.fraud.status.${s}`)}
          </Button>
        ))}
      </div>
      <ListFrame<StaffFraudSignal>
        query={query}
        empty={<EmptyState title={t("admin.fraud.empty.title")} body={t("admin.fraud.empty.body")} />}
      >
        {(rows, count) => (
          <>
            <DataTable
              bare
              testId="admin-fraud-signals"
              caption={t("admin.fraud.title")}
              rows={rows}
              rowId={(s) => String(s.uuid)}
              columns={[
              {
                id: "c0",
                header: t("admin.fraud.col.rule"),
                cell: (s) => (
                  <>
                    {codeLabel(t, "admin.fraud.rule", s.signal)}
                  </>
                ),
              },
              {
                id: "c1",
                header: t("admin.fraud.col.subject"),
                cell: (s) => (
                  <>
                    <bdi dir="ltr" className="text-xs">
                      {s.subject_id}
                    </bdi>
                  </>
                ),
              },
              {
                id: "c2",
                header: t("admin.fraud.col.weight"),
                cell: (s) => (
                  <>
                    <bdi>{s.weight}</bdi>
                  </>
                ),
              },
              {
                id: "c3",
                header: t("admin.fraud.col.severity"),
                cell: (s) => (
                  <>
                    {codeLabel(t, "admin.fraud.severity", s.severity)}
                  </>
                ),
              },
              {
                id: "c4",
                header: t("admin.fraud.col.detail"),
                cell: (s) => (
                  <>
                    <bdi dir="auto">{s.detail}</bdi>
                  </>
                ),
              },
              {
                id: "c5",
                header: t("admin.fraud.col.created"),
                cell: (s) => (
                  <>
                    <bdi>{formatDate(s.created_at)}</bdi>
                  </>
                ),
              },
              {
                id: "c6",
                header: t("admin.col.actions"),
                cell: (s) => (
                  <>
                    <div className="flex flex-wrap gap-2">
                      {fraudActions(s).map((a) => (
                        <Button
                          key={a}
                          size="sm"
                          variant={a === "restrict" ? "destructive" : "outline"}
                          onClick={() => onAct({ kind: a, signal: s })}
                        >
                          {t(`admin.fraud.${a}`)}
                        </Button>
                      ))}
                    </div>
                  </>
                ),
              },
              ]}
            />
            <Pager page={page} count={count} onPage={setPage} />
          </>
        )}
      </ListFrame>
    </div>
  );
}

function Profiles({ onAct }: { onAct: (p: Pending) => void }) {
  const t = useAdminT();
  const [page, setPage] = useState(1);
  const query = useQuery({
    queryKey: ["admin", "fraud", "profiles", page],
    queryFn: () => staffFraudService.profiles({ page, page_size: PAGE_SIZE }),
    enabled: !IS_MOCK_TRANSPORT,
    placeholderData: keepPreviousData,
  });
  return (
    <ListFrame<StaffRiskProfile>
      query={query}
      empty={<EmptyState title={t("admin.fraud.empty.title")} body={t("admin.fraud.empty.body")} />}
    >
      {(rows, count) => (
        <>
          <DataTable
            bare
            testId="admin-fraud-profiles"
            caption={t("admin.fraud.title")}
            rows={rows}
            rowId={(p) => String(p.uuid)}
            columns={[
            {
              id: "c0",
              header: t("admin.fraud.col.subject"),
              cell: (p) => (
                <>
                  <bdi dir="ltr" className="text-xs">
                    {p.user}
                  </bdi>
                </>
              ),
            },
            {
              id: "c1",
              header: t("admin.fraud.col.score"),
              cell: (p) => (
                <>
                  <bdi>{p.score}</bdi>
                </>
              ),
            },
            {
              id: "c2",
              header: t("admin.fraud.col.band"),
              cell: (p) => (
                <>
                  <Badge variant={bandVariant(p.band)}>
                    {codeLabel(t, "admin.fraud.band", p.band)}
                  </Badge>
                </>
              ),
            },
            {
              id: "c3",
              header: t("admin.fraud.col.hold"),
              cell: (p) => (
                <>
                  {p.payout_hold ? t("admin.fraud.hold.on") : t("admin.fraud.hold.off")}
                </>
              ),
            },
            {
              id: "c4",
              header: t("admin.col.actions"),
              cell: (p) => (
                <>
                  {canClearHold(p) ? (
                    <Button size="sm" variant="outline" onClick={() => onAct({ kind: "clearhold", profile: p })}>
                      {t("admin.fraud.clearhold")}
                    </Button>
                  ) : null}
                </>
              ),
            },
            ]}
          />
          <Pager page={page} count={count} onPage={setPage} />
        </>
      )}
    </ListFrame>
  );
}

export function AdminFraudPage() {
  const t = useAdminT();
  const client = useQueryClient();
  const [tab, setTab] = useState<"signals" | "profiles">("signals");
  const [pending, setPending] = useState<Pending | null>(null);
  const run = useMutation({
    mutationFn: async (reason: string) => {
      const p = pending!;
      if (p.kind === "clearhold") return staffFraudService.clearHold(p.profile.user, reason);
      if (p.kind === "restrict") return staffFraudService.restrict(p.signal.uuid, reason);
      return staffFraudService.review(p.signal.uuid, p.kind, reason);
    },
    onSuccess: () => {
      toast.success(t("admin.fraud.done"));
      setPending(null);
      void client.invalidateQueries({ queryKey: ["admin", "fraud"] });
    },
    onError: (error) => failToast(t, error),
  });
  return (
    <LiveOnly id="fraud">
      <Heading title={t("admin.fraud.title")} lead={t("admin.fraud.lead")} />
      <div className="flex gap-2" role="tablist">
        {(["signals", "profiles"] as const).map((k) => (
          <Button
            key={k}
            role="tab"
            aria-selected={tab === k}
            size="sm"
            variant={tab === k ? "default" : "outline"}
            onClick={() => setTab(k)}
          >
            {t(`admin.fraud.tab.${k}`)}
          </Button>
        ))}
      </div>
      {tab === "signals" ? <Signals onAct={setPending} /> : <Profiles onAct={setPending} />}
      <ReasonDialog
        open={pending !== null}
        onOpenChange={(open) => !open && setPending(null)}
        title={pending ? t(`admin.fraud.dialog.${pending.kind}`) : ""}
        description={t("admin.fraud.dialog.body")}
        label={t("admin.fraud.dialog.reason")}
        confirmLabel={pending ? t(`admin.fraud.${pending.kind === "clearhold" ? "clearhold" : pending.kind}`) : ""}
        destructive={pending?.kind === "restrict"}
        pending={run.isPending}
        onConfirm={(reason) => run.mutate(reason)}
      />
    </LiveOnly>
  );
}
