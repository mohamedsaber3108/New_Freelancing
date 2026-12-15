/**
 * Admin AI usage screen (Spec 05). Cost per day, per engine and per model, cache hit rate,
 * failure rate, budget use, engine routing and the quality-set scores. Numbers come from
 * /staff/ai/overview; a missing figure is shown as text, never as 0.
 */
import { useQuery } from "@tanstack/react-query";
import type { ReactNode } from "react";

import { AsyncState, EmptyState, InlineLoading } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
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
import { staffService, type StaffAiOverview, type StaffAiRow } from "@/services/staff";

import { Heading, LiveOnly } from "./users-pages";

const POLL_MS = 30_000;

function useFormats() {
  const { locale, formatNumber } = useI18n();
  const tag = locale === "ar" ? "ar-EG" : "en-US";
  const percent = new Intl.NumberFormat(tag, { style: "percent", maximumFractionDigits: 1 });
  const usd = new Intl.NumberFormat(tag, {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 4,
  });
  return {
    formatNumber,
    pct: (v: number | null, none: string) => (v === null ? none : percent.format(v)),
    usd: (v: string) => usd.format(Number(v)),
  };
}

function Card({ label, value }: { label: string; value: ReactNode }) {
  return (
    <div className="rounded-xl border border-border p-4">
      <div className="text-xs text-muted-foreground">{label}</div>
      <div className="mt-1 text-xl font-semibold">
        <bdi>{value}</bdi>
      </div>
    </div>
  );
}

function Totals({ row }: { row: StaffAiRow }) {
  const t = useAdminT();
  const f = useFormats();
  const none = t("admin.ai.nodata");
  return (
    <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6" data-testid="admin-ai-totals">
      <Card label={t("admin.ai.card.calls")} value={f.formatNumber(row.calls)} />
      <Card label={t("admin.ai.card.cost")} value={f.usd(row.cost_usd)} />
      <Card label={t("admin.ai.card.cache")} value={f.pct(row.cache_hit_rate, none)} />
      <Card label={t("admin.ai.card.failures")} value={f.pct(row.failure_rate, none)} />
      <Card label={t("admin.ai.card.refused")} value={f.formatNumber(row.budget_refusals)} />
      <Card
        label={t("admin.ai.card.tokens")}
        value={`${f.formatNumber(row.tokens_in)} / ${f.formatNumber(row.tokens_out)}`}
      />
    </div>
  );
}

function UsageTable({
  title,
  keyLabel,
  rows,
  testId,
}: {
  title: string;
  keyLabel: string;
  rows: { key: string; row: StaffAiRow }[];
  testId: string;
}) {
  const t = useAdminT();
  const f = useFormats();
  const none = t("admin.ai.nodata");
  return (
    <section className="grid gap-2" aria-label={title}>
      <h2 className="text-lg font-semibold">{title}</h2>
      <Table data-testid={testId}>
        <TableHeader>
          <TableRow>
            <TableHead scope="col">{keyLabel}</TableHead>
            <TableHead scope="col">{t("admin.ai.col.calls")}</TableHead>
            <TableHead scope="col">{t("admin.ai.col.cost")}</TableHead>
            <TableHead scope="col">{t("admin.ai.col.cache")}</TableHead>
            <TableHead scope="col">{t("admin.ai.col.failures")}</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {rows.map(({ key, row }) => (
            <TableRow key={key}>
              <TableCell>
                <bdi dir="ltr">{key || "-"}</bdi>
              </TableCell>
              <TableCell>
                <bdi>{f.formatNumber(row.calls)}</bdi>
              </TableCell>
              <TableCell>
                <bdi>{f.usd(row.cost_usd)}</bdi>
              </TableCell>
              <TableCell>
                <bdi>{f.pct(row.cache_hit_rate, none)}</bdi>
              </TableCell>
              <TableCell>
                <bdi>{f.pct(row.failure_rate, none)}</bdi>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </section>
  );
}

function Simple({
  title,
  lead,
  heads,
  rows,
  testId,
}: {
  title: string;
  lead: string;
  heads: string[];
  rows: ReactNode[][];
  testId: string;
}) {
  return (
    <section className="grid gap-2" aria-label={title}>
      <h2 className="text-lg font-semibold">{title}</h2>
      <p className="text-sm text-muted-foreground">{lead}</p>
      <Table data-testid={testId}>
        <TableHeader>
          <TableRow>
            {heads.map((h) => (
              <TableHead key={h} scope="col">
                {h}
              </TableHead>
            ))}
          </TableRow>
        </TableHeader>
        <TableBody>
          {rows.map((cells, i) => (
            <TableRow key={i}>
              {cells.map((c, j) => (
                <TableCell key={j}>{c}</TableCell>
              ))}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </section>
  );
}

function Overview({ data }: { data: StaffAiOverview }) {
  const t = useAdminT();
  const f = useFormats();
  const none = t("admin.ai.nodata");
  return (
    <div className="grid gap-6">
      <Totals row={data.totals} />
      <UsageTable
        title={t("admin.ai.day.title")}
        keyLabel={t("admin.ai.col.day")}
        rows={data.by_day.map((r) => ({ key: r.date, row: r }))}
        testId="admin-ai-by-day"
      />
      <UsageTable
        title={t("admin.ai.engine.title")}
        keyLabel={t("admin.ai.col.engine")}
        rows={data.by_engine.map((r) => ({ key: r.engine, row: r }))}
        testId="admin-ai-by-engine"
      />
      <UsageTable
        title={t("admin.ai.model.title")}
        keyLabel={t("admin.ai.col.model")}
        rows={data.by_model.map((r) => ({ key: r.model, row: r }))}
        testId="admin-ai-by-model"
      />
      <Simple
        title={t("admin.ai.budget.title")}
        lead={t("admin.ai.budget.lead")}
        testId="admin-ai-budgets"
        heads={[
          t("admin.ai.budget.col.scope"),
          t("admin.ai.budget.col.period"),
          t("admin.ai.budget.col.limit"),
          t("admin.ai.budget.col.spent"),
          t("admin.ai.budget.col.reserved"),
        ]}
        rows={data.budgets.map((b) => [
          <bdi key="s" dir="ltr">
            {b.scope}
          </bdi>,
          <bdi key="p">{b.period}</bdi>,
          <bdi key="l">{f.usd(b.limit_usd)}</bdi>,
          <bdi key="x">{f.usd(b.spent_usd)}</bdi>,
          <bdi key="r">{f.usd(b.reserved_usd)}</bdi>,
        ])}
      />
      <Simple
        title={t("admin.ai.routing.title")}
        lead={t("admin.ai.routing.lead")}
        testId="admin-ai-routing"
        heads={[
          t("admin.ai.col.engine"),
          t("admin.ai.routing.col.adapter"),
          t("admin.ai.col.model"),
          t("admin.ai.routing.col.status"),
        ]}
        rows={data.engines.map((e) => [
          <bdi key="e" dir="ltr">
            <code>{e.engine}</code>
          </bdi>,
          <bdi key="a" dir="ltr">
            {e.adapter}
          </bdi>,
          <bdi key="m" dir="ltr">
            {e.model || "-"}
          </bdi>,
          <Badge key="s" variant={e.enabled ? "default" : "outline"}>
            {e.enabled ? t("admin.ai.routing.on") : t("admin.ai.routing.off")}
          </Badge>,
        ])}
      />
      <Simple
        title={t("admin.ai.evals.title")}
        lead={t("admin.ai.evals.lead")}
        testId="admin-ai-evals"
        heads={[
          t("admin.ai.col.engine"),
          t("admin.ai.evals.col.cases"),
          t("admin.ai.evals.col.arabic"),
          t("admin.ai.evals.col.score"),
          t("admin.ai.evals.col.threshold"),
        ]}
        rows={data.evals.map((e) => [
          <bdi key="e" dir="ltr">
            <code>{e.engine}</code>
          </bdi>,
          <bdi key="c">{f.formatNumber(e.cases)}</bdi>,
          <bdi key="a">{f.formatNumber(e.arabic_cases)}</bdi>,
          <bdi key="s">{f.pct(e.baseline_score, none)}</bdi>,
          <bdi key="t">
            {f.pct(data.engines.find((x) => x.engine === e.engine)?.eval_threshold ?? null, none)}
          </bdi>,
        ])}
      />
    </div>
  );
}

export function AdminAiPage() {
  const t = useAdminT();
  const query = useQuery({
    queryKey: ["admin", "ai-overview"],
    queryFn: staffService.aiOverview,
    enabled: !IS_MOCK_TRANSPORT,
    refetchInterval: POLL_MS,
  });
  return (
    <>
      <Heading title={t("admin.ai.title")} lead={t("admin.ai.lead")} />
      <LiveOnly id="ai">
        <p className="text-xs text-muted-foreground">{t("admin.ai.refresh")}</p>
        <AsyncState
          query={query}
          skeleton={<InlineLoading label={t("admin.ai.loading")} />}
          isEmpty={() => false}
          empty={
            <EmptyState title={t("admin.ai.empty.title")} body={t("admin.ai.empty.body")} />
          }
        >
          {(data) =>
            data.totals.calls === 0 && data.engines.every((e) => !e.enabled) ? (
              <div className="grid gap-6">
                <EmptyState title={t("admin.ai.empty.title")} body={t("admin.ai.empty.body")} />
                <Overview data={data} />
              </div>
            ) : (
              <Overview data={data} />
            )
          }
        </AsyncState>
      </LiveOnly>
    </>
  );
}
