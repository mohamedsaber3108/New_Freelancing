/**
 * Admin audit viewer (Spec 12, task 7). Filters sit in the page (and the request), the table is
 * paged on the server. Export downloads the CSV for the same filters; it needs a fresh step-up
 * and is itself audited. The file has no before/after values and no IP addresses.
 */
import { keepPreviousData, useMutation, useQuery } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { toast } from "@/lib/toast";

import { DataTable } from "@/components/ui/data-table";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAdminT } from "@/i18n/admin";
import { useI18n } from "@/i18n/provider";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import { staffControl } from "@/services/staff-control";

import { Heading, ListFrame, LiveOnly, PAGE_SIZE, Pager, failToast } from "./users-pages";

type Filters = Record<
  "action" | "actor" | "resource_type" | "resource_id" | "date_from" | "date_to",
  string
>;
const EMPTY: Filters = {
  action: "",
  actor: "",
  resource_type: "",
  resource_id: "",
  date_from: "",
  date_to: "",
};

const clean = (f: Filters) =>
  Object.fromEntries(Object.entries(f).filter(([, v]) => v.trim() !== ""));

export function AdminAuditPage() {
  const t = useAdminT();
  const { formatDate } = useI18n();
  const [form, setForm] = useState<Filters>(EMPTY);
  const [applied, setApplied] = useState<Filters>(EMPTY);
  const [page, setPage] = useState(1);
  const query = useQuery({
    queryKey: ["admin", "audit", page, applied],
    queryFn: () => staffControl.audit({ page, page_size: PAGE_SIZE, ...clean(applied) }),
    enabled: !IS_MOCK_TRANSPORT,
    placeholderData: keepPreviousData,
  });
  const exporter = useMutation({
    mutationFn: () => staffControl.exportAudit(clean(applied)),
    onSuccess: (out) => {
      const url = URL.createObjectURL(new Blob([out.csv], { type: "text/csv;charset=utf-8" }));
      const a = document.createElement("a");
      a.href = url;
      a.download = out.filename;
      a.click();
      URL.revokeObjectURL(url);
      toast.success(out.truncated ? t("admin.ctl.audit.truncated") : t("admin.ctl.audit.exported"));
    },
    onError: (error) => failToast(t, error),
  });
  const submit = (e: FormEvent) => {
    e.preventDefault();
    setPage(1);
    setApplied(form);
  };
  const field = (key: keyof Filters, label: Parameters<typeof t>[0], type = "text") => (
    <div className="grid gap-1">
      <Label htmlFor={`audit-${key}`}>{t(label)}</Label>
      <Input
        id={`audit-${key}`}
        type={type}
        dir="ltr"
        maxLength={128}
        value={form[key]}
        onChange={(e) => setForm({ ...form, [key]: e.target.value })}
        className="w-44 max-w-full"
      />
    </div>
  );

  return (
    <LiveOnly id="audit">
      <Heading title={t("admin.ctl.audit.title")} lead={t("admin.ctl.audit.lead")} />
      <form className="flex flex-wrap items-end gap-3" role="search" onSubmit={submit}>
        {field("action", "admin.ctl.audit.f.action")}
        {field("actor", "admin.ctl.audit.f.actor")}
        {field("resource_type", "admin.ctl.audit.f.type")}
        {field("resource_id", "admin.ctl.audit.f.id")}
        {field("date_from", "admin.ctl.audit.f.from", "date")}
        {field("date_to", "admin.ctl.audit.f.to", "date")}
        <Button type="submit" variant="secondary">
          {t("admin.table.search")}
        </Button>
        <Button
          type="button"
          variant="outline"
          disabled={exporter.isPending}
          onClick={() => exporter.mutate()}
        >
          {t("admin.ctl.audit.export")}
        </Button>
      </form>
      <ListFrame query={query}>
        {(rows, count) => (
          <>
            <DataTable
              bare
              testId="admin-audit-table"
              caption={t("admin.ctl.audit.title")}
              rows={rows}
              rowId={(r) => String(r.uuid)}
              columns={[
              {
                id: "c0",
                header: t("admin.ctl.fin.col.when"),
                cell: (r) => (
                  <>
                    <bdi>{formatDate(r.created_at)}</bdi>
                  </>
                ),
              },
              {
                id: "c1",
                header: t("admin.ctl.audit.col.actor"),
                cell: (r) => (
                  <>
                    <bdi dir="ltr">{r.actor_id ? r.actor_id.slice(0, 8) : r.actor_type}</bdi>
                  </>
                ),
              },
              {
                id: "c2",
                header: t("admin.ctl.audit.f.action"),
                cell: (r) => (
                  <>
                    <bdi dir="ltr">{r.action}</bdi>
                  </>
                ),
              },
              {
                id: "c3",
                header: t("admin.ctl.audit.col.resource"),
                cell: (r) => (
                  <>
                    <bdi dir="ltr">
                      {r.resource_type}
                      {r.resource_id ? ` ${r.resource_id.slice(0, 8)}` : ""}
                    </bdi>
                  </>
                ),
              },
              {
                id: "c4",
                header: t("admin.ctl.audit.col.reason"),
                cell: (r) => (
                  <>
                    <bdi dir="auto">{r.reason}</bdi>
                  </>
                ),
              },
              ]}
            />
            <Pager page={page} count={count} onPage={setPage} />
          </>
        )}
      </ListFrame>
    </LiveOnly>
  );
}
