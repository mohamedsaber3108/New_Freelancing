/**
 * Admin feature flags (Spec 12, task 5). One screen for the flags the platform really has:
 * runtime switches and AI engine on/off (editable), and environment flags such as the payments
 * gateway (read-only: they change only with a deploy). A change asks for a reason and a fresh
 * step-up and is written to the audit log with the old and new value.
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { toast } from "@/lib/toast";

import { AsyncState, EmptyState, InlineLoading } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { DataTable } from "@/components/ui/data-table";
import { useAdminT } from "@/i18n/admin";
import { useI18n } from "@/i18n/provider";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import { staffControl, type FlagRow } from "@/services/staff-control";

import { Heading, LiveOnly, ReasonDialog, codeLabel, failToast } from "./users-pages";

type Change = { flag: FlagRow; value: boolean | null };

function shown(row: FlagRow, on: string, off: string) {
  return typeof row.value === "string" ? row.value : row.value ? on : off;
}

export function AdminFlagsPage() {
  const t = useAdminT();
  const { locale } = useI18n();
  const client = useQueryClient();
  const [change, setChange] = useState<Change | null>(null);
  const query = useQuery({
    queryKey: ["admin", "flags"],
    queryFn: staffControl.flags,
    enabled: !IS_MOCK_TRANSPORT,
  });
  const save = useMutation({
    mutationFn: (reason: string) => staffControl.setFlag(change!.flag.key, change!.value, reason),
    onSuccess: () => {
      toast.success(t("admin.ctl.flags.done"));
      setChange(null);
      void client.invalidateQueries({ queryKey: ["admin", "flags"] });
    },
    onError: (error) => failToast(t, error),
  });
  const on = t("admin.ctl.flags.on");
  const off = t("admin.ctl.flags.off");

  return (
    <LiveOnly id="flags">
      <Heading title={t("admin.ctl.flags.title")} lead={t("admin.ctl.flags.lead")} />
      <AsyncState
        query={query}
        skeleton={<InlineLoading label={t("admin.table.loading")} />}
        isEmpty={(rows) => rows.length === 0}
        empty={
          <EmptyState title={t("admin.table.empty.title")} body={t("admin.table.empty.body")} />
        }
      >
        {(rows) => (
          <DataTable
            bare
            testId="admin-flags-table"
            caption={t("admin.ctl.flags.title")}
            rows={rows}
            rowId={(r) => String(r.key)}
            columns={[
              {
                id: "c0",
                header: t("admin.ctl.flags.col.flag"),
                cell: (r) => (
                  <>
                    <bdi dir="auto">{locale === "ar" ? r.labelAr : r.labelEn}</bdi>
                    <div className="text-xs text-muted-foreground">
                      <bdi dir="ltr">{r.key}</bdi>
                      {r.detail ? (
                        <>
                          {" "}
                          · <bdi dir="ltr">{r.detail.adapter}</bdi>
                        </>
                      ) : null}
                    </div>
                  </>
                ),
              },
              {
                id: "c1",
                header: t("admin.ctl.flags.col.group"),
                cell: (r) => <>{codeLabel(t, "admin.ctl.flags.group", r.group)}</>,
              },
              {
                id: "c2",
                header: t("admin.ctl.flags.col.value"),
                cell: (r) => (
                  <>
                    <Badge variant={r.value ? "default" : "secondary"}>
                      <bdi dir="ltr">{shown(r, on, off)}</bdi>
                    </Badge>
                  </>
                ),
              },
              {
                id: "c3",
                header: t("admin.ctl.flags.col.source"),
                cell: (r) => (
                  <>
                    {r.kind === "env"
                      ? t("admin.ctl.flags.src.env")
                      : r.kind === "ai_engine"
                        ? t("admin.ctl.flags.src.engine")
                        : r.override === null
                          ? t("admin.ctl.flags.src.default")
                          : t("admin.ctl.flags.src.override")}
                  </>
                ),
              },
              {
                id: "c4",
                header: t("admin.ctl.fin.col.actions"),
                cell: (r) => (
                  <>
                    {r.editable ? (
                      <div className="flex flex-wrap gap-2">
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => setChange({ flag: r, value: !r.value })}
                        >
                          {r.value ? t("admin.ctl.flags.turnoff") : t("admin.ctl.flags.turnon")}
                        </Button>
                        {r.kind === "switch" && r.override !== null ? (
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={() => setChange({ flag: r, value: null })}
                          >
                            {t("admin.ctl.flags.clear")}
                          </Button>
                        ) : null}
                      </div>
                    ) : (
                      <span className="text-xs text-muted-foreground">
                        {t(
                          r.kind === "ai_engine"
                            ? "admin.ctl.flags.nomodel"
                            : "admin.ctl.flags.readonly",
                        )}
                      </span>
                    )}
                  </>
                ),
              },
            ]}
          />
        )}
      </AsyncState>
      <ReasonDialog
        open={change !== null}
        onOpenChange={(open) => !open && setChange(null)}
        title={t("admin.ctl.flags.confirm.title")}
        description={t("admin.ctl.flags.confirm.body")}
        label={t("admin.ctl.fin.reason")}
        confirmLabel={t("admin.ctl.fin.confirm")}
        pending={save.isPending}
        onConfirm={(reason) => save.mutate(reason)}
      />
    </LiveOnly>
  );
}
