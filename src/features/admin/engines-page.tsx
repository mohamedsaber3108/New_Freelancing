/**
 * Admin Engines screen (Spec 03). One row per registered background engine with its queue, last
 * run, 24 h success rate, p95 time and dead-letter count, plus the failed runs with a Retry button.
 * Numbers come from /staff/engines; nothing is invented. A missing figure is shown as text, not 0.
 * Retry asks for a written reason and a fresh step-up (the transport asks for the password).
 */
import { useMutation, useQuery, useQueryClient, keepPreviousData } from "@tanstack/react-query";
import { useState } from "react";
import { toast } from "sonner";

import { AsyncState, EmptyState, InlineLoading } from "@/components/states/state-views";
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
import { staffService, type StaffEngine, type StaffEngineRun } from "@/services/staff";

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

const POLL_MS = 15_000;

function EngineTable({ rows }: { rows: StaffEngine[] }) {
  const t = useAdminT();
  const { locale, formatNumber, formatDate } = useI18n();
  const percent = new Intl.NumberFormat(locale === "ar" ? "ar-EG" : "en-US", {
    style: "percent",
    maximumFractionDigits: 1,
  });
  return (
    <Table data-testid="admin-engines-table">
      <TableHeader>
        <TableRow>
          <TableHead scope="col">{t("admin.engines.col.engine")}</TableHead>
          <TableHead scope="col">{t("admin.engines.col.queue")}</TableHead>
          <TableHead scope="col">{t("admin.engines.col.last")}</TableHead>
          <TableHead scope="col">{t("admin.engines.col.success")}</TableHead>
          <TableHead scope="col">{t("admin.engines.col.p95")}</TableHead>
          <TableHead scope="col">{t("admin.engines.col.dead")}</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {rows.map((e) => (
          <TableRow key={e.name}>
            <TableCell>
              <bdi dir="ltr">
                <code>{e.name}</code>
              </bdi>
            </TableCell>
            <TableCell>{codeLabel(t, "admin.engines.queue", e.queue)}</TableCell>
            <TableCell>
              <bdi>{e.last_run_at ? formatDate(e.last_run_at) : t("admin.engines.never")}</bdi>
            </TableCell>
            <TableCell>
              <bdi>
                {e.success_rate_24h === null
                  ? t("admin.engines.nodata")
                  : percent.format(e.success_rate_24h)}
              </bdi>
            </TableCell>
            <TableCell>
              <bdi>
                {e.p95_duration_ms === null
                  ? t("admin.engines.nodata")
                  : `${formatNumber(e.p95_duration_ms)} ${t("admin.engines.ms")}`}
              </bdi>
            </TableCell>
            <TableCell>
              {e.dead_letter_count > 0 ? (
                <Badge variant="destructive">
                  <bdi>{formatNumber(e.dead_letter_count)}</bdi>
                </Badge>
              ) : (
                <bdi>{formatNumber(0)}</bdi>
              )}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}

function FailedRuns() {
  const t = useAdminT();
  const client = useQueryClient();
  const { formatDate, formatNumber } = useI18n();
  const [page, setPage] = useState(1);
  const [retrying, setRetrying] = useState<StaffEngineRun | null>(null);
  const query = useQuery({
    queryKey: ["admin", "engine-runs", page],
    queryFn: () =>
      staffService.engineRuns({ page, page_size: PAGE_SIZE, status: "failed_permanent" }),
    enabled: !IS_MOCK_TRANSPORT,
    placeholderData: keepPreviousData,
    refetchInterval: POLL_MS,
  });
  const retry = useMutation({
    mutationFn: (reason: string) => staffService.retryEngineRun(retrying!.uuid, reason),
    onSuccess: () => {
      toast.success(t("admin.engines.retry.done"));
      setRetrying(null);
      void client.invalidateQueries({ queryKey: ["admin", "engine-runs"] });
      void client.invalidateQueries({ queryKey: ["admin", "engines"] });
    },
    onError: (error) => failToast(t, error),
  });

  return (
    <section className="grid gap-3" aria-labelledby="admin-engines-runs">
      <h2 id="admin-engines-runs" className="text-lg font-semibold">
        {t("admin.engines.runs.title")}
      </h2>
      <p className="text-sm text-muted-foreground">{t("admin.engines.runs.lead")}</p>
      <ListFrame<StaffEngineRun>
        query={query}
        empty={
          <EmptyState
            title={t("admin.engines.runs.empty.title")}
            body={t("admin.engines.runs.empty.body")}
          />
        }
      >
        {(rows, count) => (
          <>
            <Table data-testid="admin-engine-runs-table">
              <TableHeader>
                <TableRow>
                  <TableHead scope="col">{t("admin.engines.col.engine")}</TableHead>
                  <TableHead scope="col">{t("admin.engines.runs.col.status")}</TableHead>
                  <TableHead scope="col">{t("admin.engines.runs.col.attempts")}</TableHead>
                  <TableHead scope="col">{t("admin.engines.runs.col.error")}</TableHead>
                  <TableHead scope="col">{t("admin.engines.runs.col.when")}</TableHead>
                  <TableHead scope="col">
                    <span className="sr-only">{t("admin.col.actions")}</span>
                  </TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {rows.map((r) => (
                  <TableRow key={r.uuid}>
                    <TableCell>
                      <bdi dir="ltr">
                        <code>{r.engine}</code>
                      </bdi>
                    </TableCell>
                    <TableCell>{codeLabel(t, "admin.engines.run.status", r.status)}</TableCell>
                    <TableCell>
                      <bdi>{formatNumber(r.attempts)}</bdi>
                    </TableCell>
                    <TableCell className="max-w-xs truncate" title={r.error}>
                      <bdi dir="auto">{r.error}</bdi>
                    </TableCell>
                    <TableCell>
                      <bdi>{formatDate(r.finished_at ?? r.created_at)}</bdi>
                    </TableCell>
                    <TableCell>
                      <Button variant="outline" size="sm" onClick={() => setRetrying(r)}>
                        {t("admin.engines.retry")}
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
      <ReasonDialog
        open={retrying !== null}
        onOpenChange={(open) => !open && setRetrying(null)}
        title={t("admin.engines.retry.title")}
        description={t("admin.engines.retry.body")}
        label={t("admin.engines.retry.reason")}
        confirmLabel={t("admin.action.confirm")}
        pending={retry.isPending}
        onConfirm={(reason) => retry.mutate(reason)}
      />
    </section>
  );
}

export function AdminEnginesPage() {
  const t = useAdminT();
  const query = useQuery({
    queryKey: ["admin", "engines"],
    queryFn: staffService.engines,
    enabled: !IS_MOCK_TRANSPORT,
    refetchInterval: POLL_MS,
  });

  return (
    <>
      <Heading title={t("admin.engines.title")} lead={t("admin.engines.lead")} />
      <LiveOnly id="engines">
        <p className="text-xs text-muted-foreground">{t("admin.engines.refresh")}</p>
        <AsyncState
          query={query}
          skeleton={<InlineLoading label={t("admin.engines.loading")} />}
          isEmpty={(rows) => rows.length === 0}
          empty={
            <EmptyState
              title={t("admin.engines.empty.title")}
              body={t("admin.engines.empty.body")}
            />
          }
        >
          {(rows) => <EngineTable rows={rows} />}
        </AsyncState>
        <FailedRuns />
      </LiveOnly>
    </>
  );
}
