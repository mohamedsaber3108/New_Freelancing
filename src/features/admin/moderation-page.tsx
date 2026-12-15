/**
 * Admin moderation queue (Spec 12, task 2) over the existing service moderation API.
 * Shows each service waiting for review with the AI screen result (advice only: staff decide),
 * oldest first. Keyboard: J / K next and previous, A approve, R reject. Reject and hide need a
 * written reason (templates fill the text; staff can edit). Nothing is decided by the AI.
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useState } from "react";
import { toast } from "@/lib/toast";

import { AsyncState, EmptyState, InlineLoading } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useAdminT, type AdminMessageKey } from "@/i18n/admin";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import {
  staffControl,
  type AiScreen,
  type ModerationAction,
  type ModerationCard,
} from "@/services/staff-control";

import { ContentModeration } from "./content-moderation";
import { Heading, LiveOnly, ReasonDialog, codeLabel, failToast } from "./users-pages";

const STATUSES = ["review", "published", "paused"] as const;

/** Reason templates. The text is filled into the box; staff may change it before sending. */
const TEMPLATES: readonly AdminMessageKey[] = [
  "admin.ctl.mod.tpl.contact",
  "admin.ctl.mod.tpl.misleading",
  "admin.ctl.mod.tpl.unclear",
  "admin.ctl.mod.tpl.prohibited",
];

function ScreenPanel({ screen }: { screen: ModerationCard["aiScreen"] }) {
  const t = useAdminT();
  if (!screen) {
    return <p className="text-sm text-muted-foreground">{t("admin.ctl.mod.screen.none")}</p>;
  }
  const s: AiScreen = screen;
  return (
    <div className="grid gap-2 text-sm" data-testid="admin-mod-screen">
      <p>
        <Badge variant={s.decision === "allow" ? "secondary" : "destructive"}>
          {codeLabel(t, "admin.ctl.mod.decision", String(s.decision))}
        </Badge>{" "}
        <span className="text-muted-foreground">
          {codeLabel(t, "admin.ctl.mod.source", s.source)}
        </span>
      </p>
      {s.reasons.length > 0 ? (
        <ul className="grid gap-1">
          {s.reasons.map((r, i) => (
            <li key={`${r.policy}-${i}`}>
              <bdi dir="auto" className="font-medium">
                {r.policy}
              </bdi>
              : <bdi dir="auto">{r.evidence}</bdi>
            </li>
          ))}
        </ul>
      ) : null}
      {s.suggestedFix ? (
        <p className="text-muted-foreground">
          {t("admin.ctl.mod.screen.fix")}: <bdi dir="auto">{s.suggestedFix}</bdi>
        </p>
      ) : null}
      <p className="text-xs text-muted-foreground">{t("admin.ctl.mod.screen.advice")}</p>
    </div>
  );
}

function Queue({ status }: { status: (typeof STATUSES)[number] }) {
  const t = useAdminT();
  const { formatDate } = useI18n();
  const client = useQueryClient();
  const [index, setIndex] = useState(0);
  const [asking, setAsking] = useState<ModerationAction | null>(null);
  const query = useQuery({
    queryKey: ["admin", "moderation", status],
    queryFn: () => staffControl.moderationQueue(status),
    enabled: !IS_MOCK_TRANSPORT,
  });
  const rows = query.data ?? [];
  const current: ModerationCard | undefined = rows[Math.min(index, Math.max(rows.length - 1, 0))];

  const decide = useMutation({
    mutationFn: ({ action, reason }: { action: ModerationAction; reason: string }) =>
      staffControl.moderate(current!.id, action, reason),
    onSuccess: () => {
      toast.success(t("admin.ctl.mod.done"));
      setAsking(null);
      void client.invalidateQueries({ queryKey: ["admin", "moderation"] });
    },
    onError: (error) => failToast(t, error),
  });

  const act = useCallback(
    (action: ModerationAction) => {
      if (!current) return;
      if (action === "approve" || action === "restore") decide.mutate({ action, reason: "" });
      else setAsking(action);
    },
    [current, decide],
  );

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement | null;
      if (e.ctrlKey || e.metaKey || e.altKey || asking) return;
      if (el && /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName)) return;
      if (el?.closest("[role=dialog]")) return;
      const k = e.key.toLowerCase();
      if (k === "j") setIndex((i) => Math.min(i + 1, Math.max(rows.length - 1, 0)));
      else if (k === "k") setIndex((i) => Math.max(i - 1, 0));
      else if (k === "a" && status === "review") act("approve");
      else if (k === "r" && status === "review") act("reject");
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [rows.length, act, asking, status]);

  return (
    <AsyncState
      query={query}
      skeleton={<InlineLoading label={t("admin.table.loading")} />}
      isEmpty={(r) => r.length === 0}
      empty={
        <EmptyState title={t("admin.ctl.mod.empty.title")} body={t("admin.ctl.mod.empty.body")} />
      }
    >
      {() => (
        <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(0,2fr)]">
          <ul className="grid content-start gap-1" aria-label={t("admin.ctl.mod.list")}>
            {rows.map((r, i) => (
              <li key={r.id}>
                <button
                  type="button"
                  onClick={() => setIndex(i)}
                  aria-current={r === current ? "true" : undefined}
                  className={cn(
                    "w-full rounded-lg border border-border px-3 py-2 text-start text-sm",
                    "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring",
                    r === current && "bg-muted",
                  )}
                >
                  <bdi dir="auto" className="block font-medium">
                    {r.title}
                  </bdi>
                  <bdi dir="auto" className="block text-xs text-muted-foreground">
                    {r.providerName}
                  </bdi>
                </button>
              </li>
            ))}
          </ul>
          {current ? (
            <article className="grid content-start gap-4 rounded-xl border border-border p-5">
              <header>
                <h2 className="text-lg font-semibold">
                  <bdi dir="auto">{current.title}</bdi>
                </h2>
                <p className="text-sm text-muted-foreground">
                  <bdi dir="auto">{current.providerName}</bdi> · {t("admin.ctl.mod.submitted")}{" "}
                  <bdi>{formatDate(current.submittedAt)}</bdi> · {t("admin.ctl.mod.due")}{" "}
                  <bdi>{formatDate(current.reviewDueAt)}</bdi>
                </p>
                {current.lastDecision ? (
                  <p className="text-sm text-muted-foreground">
                    {t("admin.ctl.mod.last")}:{" "}
                    {codeLabel(t, "admin.ctl.mod.action", current.lastDecision.action)}
                    {current.lastDecision.reason ? (
                      <>
                        {" "}
                        — <bdi dir="auto">{current.lastDecision.reason}</bdi>
                      </>
                    ) : null}
                  </p>
                ) : null}
              </header>
              <section aria-labelledby="admin-mod-ai">
                <h3 id="admin-mod-ai" className="mb-1 font-medium">
                  {t("admin.ctl.mod.screen")}
                </h3>
                <ScreenPanel screen={current.aiScreen} />
              </section>
              <div className="flex flex-wrap gap-2">
                {status === "review" ? (
                  <>
                    <Button onClick={() => act("approve")} disabled={decide.isPending}>
                      {t("admin.ctl.mod.approve")} <kbd className="ms-1 text-xs">A</kbd>
                    </Button>
                    <Button variant="destructive" onClick={() => act("reject")}>
                      {t("admin.ctl.mod.reject")} <kbd className="ms-1 text-xs">R</kbd>
                    </Button>
                  </>
                ) : null}
                {status === "published" ? (
                  <Button variant="destructive" onClick={() => act("hide")}>
                    {t("admin.ctl.mod.hide")}
                  </Button>
                ) : null}
                {status === "paused" ? (
                  <Button onClick={() => act("restore")} disabled={decide.isPending}>
                    {t("admin.ctl.mod.restore")}
                  </Button>
                ) : null}
              </div>
              <p className="text-xs text-muted-foreground">{t("admin.ctl.mod.keys")}</p>
            </article>
          ) : null}
          <ReasonDialog
            open={asking !== null}
            onOpenChange={(open) => !open && setAsking(null)}
            title={t(asking === "hide" ? "admin.ctl.mod.hide.title" : "admin.ctl.mod.reject.title")}
            description={t("admin.ctl.mod.reason.lead")}
            label={t("admin.ctl.mod.reason")}
            confirmLabel={t(asking === "hide" ? "admin.ctl.mod.hide" : "admin.ctl.mod.reject")}
            destructive
            pending={decide.isPending}
            onConfirm={(reason) => asking && decide.mutate({ action: asking, reason })}
            templates={TEMPLATES.map((k) => ({ key: k, text: t(k) }))}
          />
        </div>
      )}
    </AsyncState>
  );
}

const KINDS = ["service", "review", "message", "profile"] as const;

export function AdminModerationPage() {
  const t = useAdminT();
  const [status, setStatus] = useState<(typeof STATUSES)[number]>("review");
  const [kind, setKind] = useState<(typeof KINDS)[number]>("service");
  return (
    <LiveOnly id="moderation">
      <Heading title={t("admin.ctl.mod.title")} lead={t("admin.ctl.mod.lead")} />
      <div role="tablist" aria-label={t("admin.ctl.mod.title")} className="flex flex-wrap gap-2">
        {KINDS.map((k) => (
          <Button
            key={k}
            role="tab"
            aria-selected={k === kind}
            variant={k === kind ? "default" : "outline"}
            size="sm"
            onClick={() => setKind(k)}
          >
            {t(`admin.cmod.kind.${k}`)}
          </Button>
        ))}
      </div>
      {kind !== "service" ? (
        <>
          <p className="text-sm text-muted-foreground">{t("admin.cmod.lead")}</p>
          <ContentModeration key={kind} kind={kind} />
        </>
      ) : (
        <>
      <div role="tablist" aria-label={t("admin.ctl.mod.tabs")} className="flex gap-2">
        {STATUSES.map((s) => (
          <Button
            key={s}
            role="tab"
            aria-selected={s === status}
            variant={s === status ? "default" : "outline"}
            size="sm"
            onClick={() => setStatus(s)}
          >
            {codeLabel(t, "admin.ctl.mod.status", s)}
          </Button>
        ))}
      </div>
      <Queue key={status} status={status} />
        </>
      )}
    </LiveOnly>
  );
}
