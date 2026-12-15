/**
 * Admin Growth screen (Spec 15). Weekly funnel and cohorts from /staff/growth/funnel, and the
 * lifecycle message rules from /staff/growth/lifecycle-rules with an on/off switch that needs a
 * written reason. Numbers come from the server; a week with no events is simply absent.
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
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
import {
  staffService,
  type GrowthFunnel,
  type LifecycleRuleRow,
  type ReferralReviewRow,
} from "@/services/staff";

import { Heading, LiveOnly, ReasonDialog, codeLabel, failToast } from "./users-pages";

function FunnelTable({ data }: { data: GrowthFunnel }) {
  const t = useAdminT();
  const { locale, formatNumber, formatDate } = useI18n();
  const percent = new Intl.NumberFormat(locale === "ar" ? "ar-EG" : "en-US", {
    style: "percent",
    maximumFractionDigits: 0,
  });
  return (
    <Table data-testid="admin-growth-funnel">
      <TableHeader>
        <TableRow>
          <TableHead scope="col">{t("admin.growth.col.week")}</TableHead>
          {data.steps.map((step) => (
            <TableHead scope="col" key={step}>
              {codeLabel(t, "admin.growth.step", step)}
            </TableHead>
          ))}
        </TableRow>
      </TableHeader>
      <TableBody>
        {data.weeks.map((w) => (
          <TableRow key={w.week}>
            <TableCell>
              <bdi>{formatDate(w.week)}</bdi>
            </TableCell>
            {w.steps.map((s) => (
              <TableCell key={s.step}>
                <bdi>
                  {formatNumber(s.users)}
                  {s.conversion === null ? "" : ` (${percent.format(s.conversion)})`}
                </bdi>
              </TableCell>
            ))}
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}

function CohortTable({ data }: { data: GrowthFunnel["cohorts"] }) {
  const t = useAdminT();
  const { formatNumber, formatDate } = useI18n();
  const width = Math.max(...data.map((c) => c.retained.length));
  return (
    <Table data-testid="admin-growth-cohorts">
      <TableHeader>
        <TableRow>
          <TableHead scope="col">{t("admin.growth.col.week")}</TableHead>
          <TableHead scope="col">{t("admin.growth.cohorts.col.size")}</TableHead>
          {Array.from({ length: width }, (_, i) => (
            <TableHead scope="col" key={i}>
              <span className="sr-only">{t("admin.growth.cohorts.col.after")} </span>
              <bdi>{formatNumber(i)}</bdi>
            </TableHead>
          ))}
        </TableRow>
      </TableHeader>
      <TableBody>
        {data.map((c) => (
          <TableRow key={c.week}>
            <TableCell>
              <bdi>{formatDate(c.week)}</bdi>
            </TableCell>
            <TableCell>
              <bdi>{formatNumber(c.size)}</bdi>
            </TableCell>
            {Array.from({ length: width }, (_, i) => (
              <TableCell key={i}>
                <bdi>{c.retained[i] === undefined ? "" : formatNumber(c.retained[i] ?? 0)}</bdi>
              </TableCell>
            ))}
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}

function Funnel() {
  const t = useAdminT();
  const query = useQuery({
    queryKey: ["admin", "growth", "funnel"],
    queryFn: () => staffService.growthFunnel(8),
    enabled: !IS_MOCK_TRANSPORT,
  });
  return (
    <section className="grid gap-3" aria-labelledby="admin-growth-funnel-title">
      <h2 id="admin-growth-funnel-title" className="text-lg font-semibold">
        {t("admin.growth.funnel.title")}
      </h2>
      <p className="text-sm text-muted-foreground">{t("admin.growth.funnel.note")}</p>
      <AsyncState
        query={query}
        skeleton={<InlineLoading label={t("admin.growth.loading")} />}
        isEmpty={(d) => d.weeks.length === 0}
        empty={
          <EmptyState
            title={t("admin.growth.funnel.empty.title")}
            body={t("admin.growth.funnel.empty.body")}
          />
        }
      >
        {(data) => (
          <>
            <FunnelTable data={data} />
            {data.cohorts.length > 0 && (
              <>
                <h2 className="mt-4 text-lg font-semibold">{t("admin.growth.cohorts.title")}</h2>
                <p className="text-sm text-muted-foreground">{t("admin.growth.cohorts.lead")}</p>
                <CohortTable data={data.cohorts} />
              </>
            )}
          </>
        )}
      </AsyncState>
    </section>
  );
}

function Rules() {
  const t = useAdminT();
  const client = useQueryClient();
  const { formatNumber } = useI18n();
  const [target, setTarget] = useState<LifecycleRuleRow | null>(null);
  const query = useQuery({
    queryKey: ["admin", "growth", "rules"],
    queryFn: staffService.lifecycleRules,
    enabled: !IS_MOCK_TRANSPORT,
  });
  const toggle = useMutation({
    mutationFn: (reason: string) =>
      staffService.setLifecycleRule(target!.uuid, !target!.enabled, reason),
    onSuccess: () => {
      toast.success(t("admin.growth.rules.done"));
      setTarget(null);
      void client.invalidateQueries({ queryKey: ["admin", "growth", "rules"] });
    },
    onError: (error) => failToast(t, error),
  });

  return (
    <section className="grid gap-3" aria-labelledby="admin-growth-rules-title">
      <h2 id="admin-growth-rules-title" className="text-lg font-semibold">
        {t("admin.growth.rules.title")}
      </h2>
      <p className="text-sm text-muted-foreground">{t("admin.growth.rules.lead")}</p>
      <AsyncState
        query={query}
        skeleton={<InlineLoading label={t("admin.growth.loading")} />}
        isEmpty={(rows) => rows.length === 0}
        empty={
          <EmptyState
            title={t("admin.growth.rules.empty.title")}
            body={t("admin.growth.rules.empty.body")}
          />
        }
      >
        {(rows) => (
          <Table data-testid="admin-growth-rules">
            <TableHeader>
              <TableRow>
                <TableHead scope="col">{t("admin.growth.rules.col.rule")}</TableHead>
                <TableHead scope="col">{t("admin.growth.rules.col.trigger")}</TableHead>
                <TableHead scope="col">{t("admin.growth.rules.col.channel")}</TableHead>
                <TableHead scope="col">{t("admin.growth.rules.col.source")}</TableHead>
                <TableHead scope="col">{t("admin.growth.rules.col.drafts")}</TableHead>
                <TableHead scope="col">{t("admin.growth.rules.col.status")}</TableHead>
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
                      <code>{r.key}</code>
                    </bdi>
                  </TableCell>
                  <TableCell>
                    {codeLabel(t, "admin.growth.rules.trigger", r.trigger)}{" "}
                    <bdi>({formatNumber(r.delayHours)}h)</bdi>
                  </TableCell>
                  <TableCell>{codeLabel(t, "admin.growth.rules.channel", r.channel)}</TableCell>
                  <TableCell>{codeLabel(t, "admin.growth.rules.source", r.contentSource)}</TableCell>
                  <TableCell>
                    <bdi>{formatNumber(r.drafts)}</bdi>
                  </TableCell>
                  <TableCell>
                    <Badge variant={r.enabled ? "default" : "outline"}>
                      {t(r.enabled ? "admin.growth.rules.on" : "admin.growth.rules.off")}
                    </Badge>
                  </TableCell>
                  <TableCell>
                    <Button variant="outline" size="sm" onClick={() => setTarget(r)}>
                      {t(r.enabled ? "admin.growth.rules.turn_off" : "admin.growth.rules.turn_on")}
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </AsyncState>
      <ReasonDialog
        open={target !== null}
        onOpenChange={(open) => !open && setTarget(null)}
        title={t(target?.enabled ? "admin.growth.rules.dialog.off" : "admin.growth.rules.dialog.on")}
        description={t("admin.growth.rules.dialog.body")}
        label={t("admin.growth.rules.reason")}
        confirmLabel={t("admin.action.confirm")}
        pending={toggle.isPending}
        onConfirm={(reason) => toggle.mutate(reason)}
      />
    </section>
  );
}

function HeldReferrals() {
  const t = useAdminT();
  const client = useQueryClient();
  const { formatDate } = useI18n();
  const [target, setTarget] = useState<{ row: ReferralReviewRow; decision: "release" | "reject" } | null>(null);
  const query = useQuery({
    queryKey: ["admin", "growth", "referrals"],
    queryFn: staffService.heldReferrals,
    enabled: !IS_MOCK_TRANSPORT,
  });
  const review = useMutation({
    mutationFn: (reason: string) => staffService.reviewReferral(target!.row.uuid, target!.decision, reason),
    onSuccess: () => {
      toast.success(t("admin.growth.referrals.done"));
      setTarget(null);
      void client.invalidateQueries({ queryKey: ["admin", "growth", "referrals"] });
    },
    onError: (error) => failToast(t, error),
  });

  return (
    <section className="grid gap-3" aria-labelledby="admin-growth-referrals-title">
      <h2 id="admin-growth-referrals-title" className="text-lg font-semibold">
        {t("admin.growth.referrals.title")}
      </h2>
      <p className="text-sm text-muted-foreground">{t("admin.growth.referrals.lead")}</p>
      <AsyncState
        query={query}
        skeleton={<InlineLoading label={t("admin.growth.loading")} />}
        isEmpty={(rows) => rows.length === 0}
        empty={
          <EmptyState
            title={t("admin.growth.referrals.empty.title")}
            body={t("admin.growth.referrals.empty.body")}
          />
        }
      >
        {(rows) => (
          <Table data-testid="admin-growth-referrals">
            <TableHeader>
              <TableRow>
                <TableHead scope="col">{t("admin.growth.referrals.col.referrer")}</TableHead>
                <TableHead scope="col">{t("admin.growth.referrals.col.referred")}</TableHead>
                <TableHead scope="col">{t("admin.growth.referrals.col.flags")}</TableHead>
                <TableHead scope="col">{t("admin.growth.referrals.col.created")}</TableHead>
                <TableHead scope="col">
                  <span className="sr-only">{t("admin.col.actions")}</span>
                </TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {rows.map((r) => (
                <TableRow key={r.uuid}>
                  <TableCell>
                    <bdi dir="ltr">{r.referrer}</bdi>
                  </TableCell>
                  <TableCell>
                    <bdi dir="ltr">{r.referred}</bdi>
                  </TableCell>
                  <TableCell>
                    {r.flags.map((f) => codeLabel(t, "admin.growth.referrals.flag", f)).join(", ")}
                  </TableCell>
                  <TableCell>
                    <bdi>{formatDate(r.createdAt)}</bdi>
                  </TableCell>
                  <TableCell className="flex gap-2">
                    <Button variant="outline" size="sm" onClick={() => setTarget({ row: r, decision: "release" })}>
                      {t("admin.growth.referrals.release")}
                    </Button>
                    <Button variant="outline" size="sm" onClick={() => setTarget({ row: r, decision: "reject" })}>
                      {t("admin.growth.referrals.reject")}
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </AsyncState>
      <ReasonDialog
        open={target !== null}
        onOpenChange={(open) => !open && setTarget(null)}
        title={t(target?.decision === "reject" ? "admin.growth.referrals.dialog.reject" : "admin.growth.referrals.dialog.release")}
        description={t("admin.growth.referrals.dialog.body")}
        label={t("admin.growth.rules.reason")}
        confirmLabel={t("admin.action.confirm")}
        destructive={target?.decision === "reject"}
        pending={review.isPending}
        onConfirm={(reason) => review.mutate(reason)}
      />
    </section>
  );
}

export function AdminGrowthPage() {
  const t = useAdminT();
  return (
    <>
      <Heading title={t("admin.growth.title")} lead={t("admin.growth.lead")} />
      <LiveOnly id="growth">
        <Funnel />
        <Rules />
        <HeldReferrals />
      </LiveOnly>
    </>
  );
}
