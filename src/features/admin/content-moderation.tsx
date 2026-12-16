/**
 * Moderation tabs for reviews, chat messages and profiles (Spec 12 task 2). Same staff
 * permission and audit as the services queue. The rule screen is shown as advice; a person
 * decides, with a written reason for reject, hide and remove. Nothing is deleted.
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { toast } from "@/lib/toast";

import { AsyncState, EmptyState, InlineLoading } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useAdminT } from "@/i18n/admin";
import { useI18n } from "@/i18n/provider";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import {
  staffControl,
  type ContentAction,
  type ContentCard,
  type ContentKind,
} from "@/services/staff-control";

import {
  CONTENT_STATUSES,
  DEFAULT_STATUS,
  contentActions,
  reasonRequired,
} from "./content-moderation-logic";
import { ReasonDialog, codeLabel, failToast } from "./users-pages";

export function ContentModeration({ kind }: { kind: ContentKind }) {
  const t = useAdminT();
  const { formatDate } = useI18n();
  const client = useQueryClient();
  const [status, setStatus] = useState<string>(DEFAULT_STATUS[kind]);
  const [asking, setAsking] = useState<{ card: ContentCard; action: ContentAction } | null>(null);
  const query = useQuery({
    queryKey: ["admin", "content-moderation", kind, status],
    queryFn: () => staffControl.contentQueue(kind, status),
    enabled: !IS_MOCK_TRANSPORT,
  });
  const decide = useMutation({
    mutationFn: (v: { card: ContentCard; action: ContentAction; reason: string }) =>
      staffControl.moderateContent(kind, v.card.id, v.action, v.reason),
    onSuccess: () => {
      toast.success(t("admin.ctl.mod.done"));
      setAsking(null);
      void client.invalidateQueries({ queryKey: ["admin", "content-moderation"] });
    },
    onError: (error) => failToast(t, error),
  });
  const run = (card: ContentCard, action: ContentAction) => {
    if (reasonRequired(action)) setAsking({ card, action });
    else decide.mutate({ card, action, reason: "" });
  };
  return (
    <div className="grid gap-4">
      <div className="flex flex-wrap gap-2" role="group" aria-label={t(`admin.cmod.kind.${kind}`)}>
        {CONTENT_STATUSES[kind].map((s) => (
          <Button
            key={s}
            size="sm"
            variant={s === status ? "default" : "outline"}
            aria-pressed={s === status}
            onClick={() => setStatus(s)}
          >
            {codeLabel(t, "admin.cmod.status", s)}
          </Button>
        ))}
      </div>
      <AsyncState
        query={query}
        skeleton={<InlineLoading label={t("admin.table.loading")} />}
        isEmpty={(rows) => rows.length === 0}
        empty={<EmptyState title={t("admin.cmod.empty.title")} body={t("admin.cmod.empty.body")} />}
      >
        {(rows) => (
          <ul className="grid gap-3" data-testid="admin-content-moderation">
            {rows.map((c) => (
              <li key={c.id} className="grid gap-2 rounded-xl border border-border p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="font-medium">
                    <bdi dir="auto">{c.title}</bdi>
                  </h3>
                  <Badge variant="secondary">{codeLabel(t, "admin.cmod.status", c.status)}</Badge>
                </div>
                <p className="text-xs text-muted-foreground">
                  {t("admin.cmod.author")} <bdi dir="auto">{c.author}</bdi> · {t("admin.cmod.seen")}{" "}
                  <bdi>{formatDate(c.createdAt)}</bdi>
                </p>
                <p className="whitespace-pre-line text-sm">
                  <bdi dir="auto">{c.excerpt}</bdi>
                </p>
                {c.screen && c.screen.decision !== "allow" ? (
                  <p className="text-xs text-muted-foreground">
                    {t("admin.ctl.mod.screen")}:{" "}
                    {codeLabel(t, "admin.ctl.mod.decision", String(c.screen.decision))}
                    {c.screen.reasons.length > 0
                      ? ` — ${c.screen.reasons.map((r) => r.policy).join(", ")}`
                      : ""}
                  </p>
                ) : null}
                {c.lastDecision ? (
                  <p className="text-xs text-muted-foreground">
                    {t("admin.ctl.mod.last")}: {codeLabel(t, "admin.cmod.action", c.lastDecision.action)}
                    {c.lastDecision.reason ? (
                      <>
                        {" "}
                        — <bdi dir="auto">{c.lastDecision.reason}</bdi>
                      </>
                    ) : null}
                  </p>
                ) : null}
                <div className="flex flex-wrap gap-2">
                  {contentActions(kind, c.status).map((a) => (
                    <Button
                      key={a}
                      size="sm"
                      variant={reasonRequired(a) ? "destructive" : "outline"}
                      disabled={decide.isPending}
                      onClick={() => run(c, a as ContentAction)}
                    >
                      {codeLabel(t, "admin.cmod.action", a)}
                    </Button>
                  ))}
                </div>
              </li>
            ))}
          </ul>
        )}
      </AsyncState>
      <ReasonDialog
        open={asking !== null}
        onOpenChange={(open) => !open && setAsking(null)}
        title={t("admin.cmod.reason.title")}
        description={t("admin.ctl.mod.reason.lead")}
        label={t("admin.ctl.mod.reason")}
        confirmLabel={asking ? codeLabel(t, "admin.cmod.action", asking.action) : ""}
        destructive
        pending={decide.isPending}
        onConfirm={(reason) => asking && decide.mutate({ ...asking, reason })}
        templates={[
          { key: "fake", text: t("admin.cmod.tpl.fake") },
          { key: "abuse", text: t("admin.cmod.tpl.abuse") },
          { key: "off", text: t("admin.cmod.tpl.offplatform") },
          { key: "contact", text: t("admin.ctl.mod.tpl.contact") },
        ]}
      />
    </div>
  );
}
