/**
 * Fraud review queue (Spec 09 task 9). Two tabs over the staff API: open signals (confirm or
 * dismiss with a reason; a confirmed signal can lead to restricting the account) and risk scores
 * (clear a payout hold). A signal is a lead, never a verdict, and nothing here is automatic.
 * Confirming or dismissing needs a reason. Restricting and clearing a hold also need a fresh
 * step-up, which the HTTP transport asks for.
 */
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { toast } from "sonner";

import { EmptyState } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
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
            <Table data-testid="admin-fraud-signals">
              <TableHeader>
                <TableRow>
                  <TableHead scope="col">{t("admin.fraud.col.rule")}</TableHead>
                  <TableHead scope="col">{t("admin.fraud.col.subject")}</TableHead>
                  <TableHead scope="col">{t("admin.fraud.col.weight")}</TableHead>
                  <TableHead scope="col">{t("admin.fraud.col.severity")}</TableHead>
                  <TableHead scope="col">{t("admin.fraud.col.detail")}</TableHead>
                  <TableHead scope="col">{t("admin.fraud.col.created")}</TableHead>
                  <TableHead scope="col">
                    <span className="sr-only">{t("admin.col.actions")}</span>
                  </TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {rows.map((s) => (
                  <TableRow key={s.uuid}>
                    <TableCell>{codeLabel(t, "admin.fraud.rule", s.signal)}</TableCell>
                    <TableCell>
                      <bdi dir="ltr" className="text-xs">
                        {s.subject_id}
                      </bdi>
                    </TableCell>
                    <TableCell>
                      <bdi>{s.weight}</bdi>
                    </TableCell>
                    <TableCell>{codeLabel(t, "admin.fraud.severity", s.severity)}</TableCell>
                    <TableCell>
                      <bdi dir="auto">{s.detail}</bdi>
                    </TableCell>
                    <TableCell>
                      <bdi>{formatDate(s.created_at)}</bdi>
                    </TableCell>
                    <TableCell>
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
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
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
          <Table data-testid="admin-fraud-profiles">
            <TableHeader>
              <TableRow>
                <TableHead scope="col">{t("admin.fraud.col.subject")}</TableHead>
                <TableHead scope="col">{t("admin.fraud.col.score")}</TableHead>
                <TableHead scope="col">{t("admin.fraud.col.band")}</TableHead>
                <TableHead scope="col">{t("admin.fraud.col.hold")}</TableHead>
                <TableHead scope="col">
                  <span className="sr-only">{t("admin.col.actions")}</span>
                </TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {rows.map((p) => (
                <TableRow key={p.uuid}>
                  <TableCell>
                    <bdi dir="ltr" className="text-xs">
                      {p.user}
                    </bdi>
                  </TableCell>
                  <TableCell>
                    <bdi>{p.score}</bdi>
                  </TableCell>
                  <TableCell>
                    <Badge variant={bandVariant(p.band)}>
                      {codeLabel(t, "admin.fraud.band", p.band)}
                    </Badge>
                  </TableCell>
                  <TableCell>{p.payout_hold ? t("admin.fraud.hold.on") : t("admin.fraud.hold.off")}</TableCell>
                  <TableCell>
                    {canClearHold(p) ? (
                      <Button size="sm" variant="outline" onClick={() => onAct({ kind: "clearhold", profile: p })}>
                        {t("admin.fraud.clearhold")}
                      </Button>
                    ) : null}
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
