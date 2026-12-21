/**
 * Runtime config forms (Spec 12 task 6): AI budgets, new-talent exploration share, ranking
 * weights and the weekly payout job. Limits are checked here and again on the server. Every save
 * asks for a reason and a fresh step-up, and the server audits the old and new values.
 */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { toast } from "@/lib/toast";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";
import { useAdminT, type AdminMessageKey } from "@/i18n/admin";
import {
  staffControl,
  type RuntimeConfigView,
  type RuntimeSection,
} from "@/services/staff-control";

import {
  AI_BUDGET_KEYS,
  changedOnly,
  checkBudget,
  checkPayout,
  checkShare,
  checkWeights,
  toWeights,
} from "./runtime-config-logic";
import { ReasonDialog, failToast } from "./users-pages";

type Save = { section: RuntimeSection; values: Record<string, unknown> };

function useSave(onDone: () => void) {
  const t = useAdminT();
  const client = useQueryClient();
  return useMutation({
    mutationFn: (v: Save & { reason: string }) =>
      staffControl.saveRuntime(v.section, v.values, v.reason),
    onSuccess: () => {
      toast.success(t("admin.rcfg.saved"));
      onDone();
      void client.invalidateQueries({ queryKey: ["admin", "config"] });
    },
    onError: (error) => failToast(t, error),
  });
}

function Field({
  id,
  label,
  value,
  error,
  onChange,
}: {
  id: string;
  label: string;
  value: string;
  error?: string | undefined;
  onChange: (v: string) => void;
}) {
  return (
    <div className="grid gap-1">
      <Label htmlFor={id}>{label}</Label>
      <Input
        id={id}
        inputMode="decimal"
        dir="ltr"
        value={value}
        aria-invalid={!!error}
        onChange={(e) => onChange(e.target.value)}
      />
      {error ? <p className="text-xs text-destructive">{error}</p> : null}
    </div>
  );
}

function Card({
  title,
  lead,
  children,
  disabled,
  onSubmit,
}: {
  title: string;
  lead?: string;
  children: React.ReactNode;
  disabled: boolean;
  onSubmit: (e: FormEvent) => void;
}) {
  const t = useAdminT();
  return (
    <form className="grid gap-3 rounded-xl border border-border p-4" onSubmit={onSubmit} noValidate>
      <h3 className="text-base font-semibold">{title}</h3>
      {lead ? <p className="text-sm text-muted-foreground">{lead}</p> : null}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">{children}</div>
      <div>
        <Button type="submit" disabled={disabled}>
          {t("admin.rcfg.save")}
        </Button>
      </div>
    </form>
  );
}

export function RuntimeConfigForms({ runtime }: { runtime: RuntimeConfigView }) {
  const t = useAdminT();
  const [asking, setAsking] = useState<Save | null>(null);
  const save = useSave(() => setAsking(null));

  const baseBudgets = Object.fromEntries(
    AI_BUDGET_KEYS.map((k) => [k, String(runtime.aiBudgets.values[k] ?? "")]),
  );
  const [budgets, setBudgets] = useState(baseBudgets);
  const budgetChanges = changedOnly(budgets, baseBudgets);
  const budgetErrors = Object.fromEntries(
    Object.entries(budgetChanges)
      .map(([k, v]) => [k, checkBudget(v, Number(runtime.aiBudgets.max))] as const)
      .filter(([, e]) => e !== null),
  ) as Record<string, string>;

  const [share, setShare] = useState(String(runtime.explorationShare.value));
  const shareError = checkShare(share, runtime.explorationShare.max);
  const shareDirty = share !== String(runtime.explorationShare.value);

  const baseWeights = Object.fromEntries(
    runtime.ranking.keys.map((k) => [k, String(runtime.ranking.current?.weights[k] ?? "")]),
  );
  const [weights, setWeights] = useState(baseWeights);
  const weightErrors = checkWeights(weights);
  const weightsDirty = Object.keys(changedOnly(weights, baseWeights)).length > 0;

  const pay = runtime.payoutSchedule;
  const [day, setDay] = useState(pay?.dayOfWeek ?? "");
  const [hour, setHour] = useState(pay?.hour ?? "");
  const [on, setOn] = useState(pay?.enabled ?? false);
  const payErrors = checkPayout(day, hour);
  const payDirty = !!pay && (day !== pay.dayOfWeek || hour !== pay.hour || on !== pay.enabled);

  const guard = (ok: boolean, next: Save) => (e: FormEvent) => {
    e.preventDefault();
    if (ok) setAsking(next);
  };

  return (
    <section className="grid gap-4" aria-labelledby="rcfg" data-testid="admin-runtime-config">
      <div>
        <h2 id="rcfg" className="text-lg font-semibold">
          {t("admin.rcfg.title")}
        </h2>
        <p className="text-sm text-muted-foreground">{t("admin.rcfg.lead")}</p>
      </div>

      <Card
        title={t("admin.rcfg.ai.title")}
        disabled={Object.keys(budgetChanges).length === 0 || Object.keys(budgetErrors).length > 0}
        onSubmit={guard(
          Object.keys(budgetChanges).length > 0 && Object.keys(budgetErrors).length === 0,
          { section: "ai_budgets", values: budgetChanges },
        )}
      >
        {AI_BUDGET_KEYS.map((k) => (
          <Field
            key={k}
            id={`rcfg-ai-${k}`}
            label={t(`admin.rcfg.ai.${k}`)}
            value={budgets[k] ?? ""}
            error={budgetErrors[k]}
            onChange={(v) => setBudgets({ ...budgets, [k]: v })}
          />
        ))}
      </Card>

      <Card
        title={t("admin.rcfg.explore.title")}
        lead={t("admin.rcfg.explore.lead")}
        disabled={!shareDirty || shareError !== null}
        onSubmit={guard(shareDirty && shareError === null, {
          section: "exploration",
          values: { share },
        })}
      >
        <Field
          id="rcfg-share"
          label={t("admin.rcfg.explore.share")}
          value={share}
          error={shareError ?? undefined}
          onChange={setShare}
        />
      </Card>

      <Card
        title={t("admin.rcfg.rank.title")}
        lead={
          runtime.ranking.current
            ? `${t("admin.rcfg.rank.lead")} ${t("admin.rcfg.rank.version")}: ${runtime.ranking.current.version}`
            : t("admin.rcfg.rank.none")
        }
        disabled={!weightsDirty || Object.keys(weightErrors).length > 0}
        onSubmit={guard(weightsDirty && Object.keys(weightErrors).length === 0, {
          section: "ranking",
          values: { weights: toWeights(weights) },
        })}
      >
        {runtime.ranking.keys.map((k) => (
          <Field
            key={k}
            id={`rcfg-w-${k}`}
            label={k}
            value={weights[k] ?? ""}
            error={weightErrors[k]}
            onChange={(v) => setWeights({ ...weights, [k]: v })}
          />
        ))}
        {weightErrors["_sum"] ? (
          <p role="alert" className="text-sm text-destructive sm:col-span-2 lg:col-span-4">
            {t("admin.rcfg.rank.sum")}
          </p>
        ) : null}
      </Card>

      <Card
        title={t("admin.rcfg.pay.title")}
        lead={pay ? t("admin.rcfg.pay.lead") : t("admin.rcfg.pay.none")}
        disabled={!payDirty || Object.keys(payErrors).length > 0}
        onSubmit={guard(payDirty && Object.keys(payErrors).length === 0, {
          section: "payout_schedule",
          values: { dayOfWeek: Number(day), hour: Number(hour), enabled: on },
        })}
      >
        {pay ? (
          <>
            <Field id="rcfg-day" label={t("admin.rcfg.pay.day")} value={day} error={payErrors["dayOfWeek"]} onChange={setDay} />
            <Field id="rcfg-hour" label={t("admin.rcfg.pay.hour")} value={hour} error={payErrors["hour"]} onChange={setHour} />
            <label className="flex items-center gap-2 text-sm">
              <Checkbox checked={on} onCheckedChange={(v) => setOn(v === true)} />
              {t("admin.rcfg.pay.enabled")}
            </label>
          </>
        ) : null}
      </Card>

      <ReasonDialog
        open={asking !== null}
        onOpenChange={(open) => !open && setAsking(null)}
        title={t("admin.rcfg.confirm.title")}
        description={t("admin.rcfg.confirm.body")}
        label={t("admin.ctl.fin.reason" as AdminMessageKey)}
        confirmLabel={t("admin.rcfg.save")}
        pending={save.isPending}
        onConfirm={(reason) => asking && save.mutate({ ...asking, reason })}
      />
    </section>
  );
}
