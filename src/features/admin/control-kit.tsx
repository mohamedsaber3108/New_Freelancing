/**
 * Shared pieces for the Spec 12 admin screens: a paged table with an optional status filter, and
 * a reason-only confirmation. Server-side paging and filters; rows come from the staff API only.
 */
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";

import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useAdminT, type AdminMessageKey } from "@/i18n/admin";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import type { Paginated } from "@/types";

import { ListFrame, PAGE_SIZE, Pager, codeLabel } from "./users-pages";

export type Column<R> = { header: AdminMessageKey; cell: (row: R) => ReactNode };

export function DataList<R extends { uuid: string }>({
  id,
  fetcher,
  columns,
  statuses,
  statusPrefix,
  query: extra,
}: {
  id: string;
  fetcher: (q: Record<string, string | number>) => Promise<Paginated<R>>;
  columns: Column<R>[];
  /** Values for the status filter; leave out for no filter. */
  statuses?: readonly string[];
  /** Message prefix for the status labels: `${prefix}.${status}`, shown as-is when unknown. */
  statusPrefix?: string;
  query?: Record<string, string>;
}) {
  const t = useAdminT();
  const [page, setPage] = useState(1);
  const [status, setStatus] = useState("");
  const query = useQuery({
    queryKey: ["admin", id, page, status, extra],
    queryFn: () =>
      fetcher({ page, page_size: PAGE_SIZE, ...(status ? { status } : {}), ...(extra ?? {}) }),
    enabled: !IS_MOCK_TRANSPORT,
    placeholderData: keepPreviousData,
  });
  return (
    <section className="grid gap-3" data-testid={`admin-list-${id}`}>
      {statuses ? (
        <div className="grid max-w-xs gap-1">
          <Label htmlFor={`admin-status-${id}`}>{t("admin.col.status")}</Label>
          <select
            id={`admin-status-${id}`}
            value={status}
            onChange={(e) => {
              setStatus(e.target.value);
              setPage(1);
            }}
            className="h-9 rounded-md border border-input bg-background px-2 text-sm"
          >
            <option value="">{t("admin.ctl.filter.all")}</option>
            {statuses.map((s) => (
              <option key={s} value={s}>
                {statusPrefix ? codeLabel(t, statusPrefix, s) : s}
              </option>
            ))}
          </select>
        </div>
      ) : null}
      <ListFrame<R> query={query}>
        {(rows, count) => (
          <>
            <Table>
              <TableHeader>
                <TableRow>
                  {columns.map((c) => (
                    <TableHead key={c.header} scope="col">
                      {t(c.header)}
                    </TableHead>
                  ))}
                </TableRow>
              </TableHeader>
              <TableBody>
                {rows.map((row) => (
                  <TableRow key={row.uuid}>
                    {columns.map((c) => (
                      <TableCell key={c.header}>{c.cell(row)}</TableCell>
                    ))}
                  </TableRow>
                ))}
              </TableBody>
            </Table>
            <Pager page={page} count={count} onPage={setPage} />
          </>
        )}
      </ListFrame>
    </section>
  );
}

/** A small button row used for per-row actions. */
export function RowActions({ children }: { children: ReactNode }) {
  return <div className="flex flex-wrap gap-2">{children}</div>;
}

export function ActionButton({
  label,
  onClick,
  destructive,
  disabled,
}: {
  label: string;
  onClick: () => void;
  destructive?: boolean;
  disabled?: boolean;
}) {
  return (
    <Button
      size="sm"
      variant={destructive ? "destructive" : "outline"}
      onClick={onClick}
      disabled={disabled}
    >
      {label}
    </Button>
  );
}
