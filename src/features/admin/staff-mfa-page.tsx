/**
 * Admin Staff MFA (Spec 12, task 1). Shows who among the staff has confirmed a second factor.
 * STAFF_MFA_REQUIRED stays off until the owner turns it on in the server environment; this
 * page only reads. It tells the owner when everyone is enrolled and it is safe to switch on.
 */
import { useQuery } from "@tanstack/react-query";

import { AsyncState, InlineLoading } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { DataTable } from "@/components/ui/data-table";
import { useAdminT } from "@/i18n/admin";
import { useI18n } from "@/i18n/provider";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import { staffControl } from "@/services/staff-control";

import { Heading, LiveOnly } from "./users-pages";

export function AdminStaffMfaPage() {
  const t = useAdminT();
  const { formatDate, formatNumber } = useI18n();
  const query = useQuery({
    queryKey: ["admin", "mfa-status"],
    queryFn: staffControl.mfaStatus,
    enabled: !IS_MOCK_TRANSPORT,
  });
  return (
    <LiveOnly id="staffmfa">
      <Heading title={t("admin.ctl.mfa.title")} lead={t("admin.ctl.mfa.lead")} />
      <AsyncState query={query} skeleton={<InlineLoading label={t("admin.table.loading")} />}>
        {(s) => (
          <>
            <p
              className="rounded-lg border border-border p-3 text-sm"
              role="status"
              data-testid="admin-mfa-summary"
            >
              {s.required
                ? t("admin.ctl.mfa.on")
                : s.readyToRequire
                  ? t("admin.ctl.mfa.ready")
                  : t("admin.ctl.mfa.off")}{" "}
              {t("admin.ctl.mfa.missing")}: <bdi>{formatNumber(s.unenrolled)}</bdi>
            </p>
            <DataTable
              bare
              testId="admin-mfa-table"
              caption={t("admin.ctl.mfa.title")}
              rows={s.staff}
              rowId={(u) => String(u.uuid)}
              columns={[
                {
                  id: "c0",
                  header: t("admin.col.email"),
                  cell: (u) => (
                    <>
                      <bdi dir="ltr">{u.email}</bdi>
                    </>
                  ),
                },
                {
                  id: "c1",
                  header: t("admin.col.role"),
                  cell: (u) => (
                    <>
                      <bdi>{u.role}</bdi>
                    </>
                  ),
                },
                {
                  id: "c2",
                  header: t("admin.ctl.mfa.col.last"),
                  cell: (u) => (
                    <>
                      <bdi>{u.lastLogin ? formatDate(u.lastLogin) : t("admin.ctl.mfa.never")}</bdi>
                    </>
                  ),
                },
                {
                  id: "c3",
                  header: t("admin.ctl.mfa.col.enrolled"),
                  cell: (u) => (
                    <>
                      <Badge variant={u.enrolled ? "secondary" : "destructive"}>
                        {u.enrolled ? t("admin.ctl.mfa.yes") : t("admin.ctl.mfa.no")}
                      </Badge>
                    </>
                  ),
                },
              ]}
            />
          </>
        )}
      </AsyncState>
    </LiveOnly>
  );
}
