/**
 * Admin config (Spec 12, task 6): fees, auto-release days, warranty and payout minimum.
 * Limits come from the server and are checked again there. Saving makes a new schedule version
 * and writes before and after to the audit log. Secrets are never shown here. AI budgets and the
 * ranking weights are shown read-only: they are changed elsewhere.
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { toast } from "sonner";

import { AsyncState, InlineLoading } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAdminT, type AdminMessageKey } from "@/i18n/admin";
import { IS_MOCK_TRANSPORT, toApiError } from "@/services/api-client";
import { staffControl, type ConfigView } from "@/services/staff-control";

import { Heading, LiveOnly, ReasonDialog, failToast } from "./users-pages";

const WHOLE = new Set(["auto_release_days", "warranty_days"]);

function FeesForm({ config }: { config: ConfigView }) {
  const t = useAdminT();
  const client = useQueryClient();
  const base = config.fees.values;
  const [draft, setDraft] = useState<Record<string, string>>(base);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [asking, setAsking] = useState(false);
  const changed = Object.fromEntries(Object.entries(draft).filter(([k, v]) => v !== base[k]));
  const dirty = Object.keys(changed).length > 0;

  // Same limits as the server; the server answer wins.
  const check = (): Record<string, string> => {
    const out: Record<string, string> = {};
    for (const [key, value] of Object.entries(changed)) {
      const [low, high] = config.fees.limits[key] ?? ["0", "0"];
      const n = Number(value);
      if (value.trim() === "" || !Number.isFinite(n) || n < Number(low) || n > Number(high)) {
        out[key] = `${low} – ${high}`;
      } else if (WHOLE.has(key) && !Number.isInteger(n)) {
        out[key] = t("admin.ctl.cfg.whole");
      }
    }
    return out;
  };

  const save = useMutation({
    mutationFn: (reason: string) => staffControl.saveFees(changed, reason),
    onSuccess: () => {
      toast.success(t("admin.ctl.cfg.saved"));
      setAsking(false);
      void client.invalidateQueries({ queryKey: ["admin", "config"] });
    },
    onError: (error) => {
      setAsking(false);
      const fields = toApiError(error).fieldErrors;
      if (fields) {
        setErrors(
          Object.fromEntries(
            Object.entries(fields).map(([k, v]) => [k, Array.isArray(v) ? v.join(" ") : String(v)]),
          ),
        );
      }
      failToast(t, error);
    },
  });

  const submit = (e: FormEvent) => {
    e.preventDefault();
    const found = check();
    setErrors(found);
    if (Object.keys(found).length === 0 && dirty) setAsking(true);
  };

  return (
    <form className="grid gap-4" onSubmit={submit} noValidate>
      <fieldset className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <legend className="mb-2 text-lg font-semibold">{t("admin.ctl.cfg.fees")}</legend>
        {Object.keys(base).map((key) => {
          const id = `cfg-${key}`;
          const [low, high] = config.fees.limits[key] ?? ["", ""];
          return (
            <div key={key} className="grid gap-1">
              <Label htmlFor={id}>{t(`admin.ctl.cfg.f.${key}` as AdminMessageKey)}</Label>
              <Input
                id={id}
                inputMode="decimal"
                dir="ltr"
                value={draft[key] ?? ""}
                aria-invalid={!!errors[key]}
                aria-describedby={`${id}-hint`}
                onChange={(e) => setDraft({ ...draft, [key]: e.target.value })}
              />
              <p
                id={`${id}-hint`}
                className={
                  errors[key] ? "text-xs text-destructive" : "text-xs text-muted-foreground"
                }
              >
                {errors[key] ?? `${low} – ${high}`}
              </p>
            </div>
          );
        })}
      </fieldset>
      <div>
        <Button type="submit" disabled={!dirty || save.isPending}>
          {t("admin.ctl.cfg.save")}
        </Button>
      </div>
      <ReasonDialog
        open={asking}
        onOpenChange={setAsking}
        title={t("admin.ctl.cfg.confirm.title")}
        description={t("admin.ctl.cfg.confirm.body")}
        label={t("admin.ctl.fin.reason")}
        confirmLabel={t("admin.ctl.cfg.save")}
        pending={save.isPending}
        onConfirm={(reason) => save.mutate(reason)}
      />
    </form>
  );
}

export function AdminConfigPage() {
  const t = useAdminT();
  const query = useQuery({
    queryKey: ["admin", "config"],
    queryFn: staffControl.config,
    enabled: !IS_MOCK_TRANSPORT,
  });
  return (
    <LiveOnly id="config">
      <Heading title={t("admin.ctl.cfg.title")} lead={t("admin.ctl.cfg.lead")} />
      <AsyncState query={query} skeleton={<InlineLoading label={t("admin.table.loading")} />}>
        {(config) => (
          <>
            <FeesForm key={JSON.stringify(config.fees.values)} config={config} />
            <section className="grid gap-2" aria-labelledby="cfg-ro">
              <h2 id="cfg-ro" className="text-lg font-semibold">
                {t("admin.ctl.cfg.readonly")}
              </h2>
              <p className="text-sm text-muted-foreground">{t("admin.ctl.cfg.readonly.lead")}</p>
              <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
                {Object.entries(config.readOnly.aiBudgetsUsd).map(([k, v]) => (
                  <div key={k} className="contents">
                    <dt className="text-muted-foreground">
                      <bdi dir="ltr">{k}</bdi>
                    </dt>
                    <dd>
                      <bdi dir="ltr">${v}</bdi>
                    </dd>
                  </div>
                ))}
                {config.readOnly.ranking ? (
                  <div className="contents">
                    <dt className="text-muted-foreground">{t("admin.ctl.cfg.ranking")}</dt>
                    <dd>
                      <bdi dir="ltr">
                        {config.readOnly.ranking.version}:{" "}
                        {Object.entries(config.readOnly.ranking.weights)
                          .map(([k, v]) => `${k} ${v}`)
                          .join(", ")}
                      </bdi>
                    </dd>
                  </div>
                ) : null}
              </dl>
            </section>
          </>
        )}
      </AsyncState>
    </LiveOnly>
  );
}
