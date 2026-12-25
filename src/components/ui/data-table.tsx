import { ArrowDown, ArrowUp, ArrowUpDown, Download, Search, SlidersHorizontal } from "lucide-react";
import { useMemo, useState, type ReactNode } from "react";

import { EmptyState } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuLabel,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useTr } from "@/i18n/provider";
import { cn } from "@/lib/utils";

export type DataTableColumn<T> = {
  id: string;
  header: string;
  cell: (row: T) => ReactNode;
  /** Provide to enable sorting and search on this column. */
  value?: (row: T) => string | number;
  className?: string;
  /** Hidden on small screens; the row still shows it in the stacked card. */
  hideOnMobile?: boolean;
};

type Props<T> = {
  rows: T[];
  columns: DataTableColumn<T>[];
  rowId: (row: T) => string;
  caption: string;
  loading?: boolean;
  pageSize?: number;
  searchPlaceholder?: string;
  /** Rendered when at least one row is selected. */
  bulkActions?: (selectedIds: string[], clear: () => void) => ReactNode;
  onExport?: (rows: T[]) => void;
  emptyTitle?: string;
  emptyBody?: string;
  emptyAction?: ReactNode;
  /** data-testid of the table element. */
  testId?: string;
  /**
   * Table only: no search, column menu or client paging, and all rows show. For a list the server
   * already pages and filters; an empty list still shows its header row.
   */
  bare?: boolean;
  /** Extra classes for one row, for example to mark the selected one. */
  rowClassName?: (row: T) => string | undefined;
};

/**
 * Accessible table with search, sort, column visibility, bulk selection,
 * export-ready action and a stacked card layout below `md`.
 */
export function DataTable<T>({
  rows,
  columns,
  rowId,
  caption,
  loading = false,
  pageSize = 10,
  searchPlaceholder = "Search",
  bulkActions,
  onExport,
  emptyTitle,
  emptyBody,
  emptyAction,
  testId,
  bare = false,
  rowClassName,
}: Props<T>) {
  const tr = useTr();
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState<{ id: string; dir: "asc" | "desc" } | null>(null);
  const [hidden, setHidden] = useState<string[]>([]);
  const [page, setPage] = useState(0);
  const [selected, setSelected] = useState<string[]>([]);

  const visible = columns.filter((c) => !hidden.includes(c.id));

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return rows;
    return rows.filter((row) =>
      columns.some((c) => c.value && String(c.value(row)).toLowerCase().includes(q)),
    );
  }, [rows, columns, query]);

  const sorted = useMemo(() => {
    if (!sort) return filtered;
    const col = columns.find((c) => c.id === sort.id);
    if (!col?.value) return filtered;
    const dir = sort.dir === "asc" ? 1 : -1;
    return [...filtered].sort((a, b) => {
      const av = col.value!(a);
      const bv = col.value!(b);
      if (typeof av === "number" && typeof bv === "number") return (av - bv) * dir;
      return String(av).localeCompare(String(bv)) * dir;
    });
  }, [filtered, sort, columns]);

  const size = bare ? Math.max(1, sorted.length) : pageSize;
  const pageCount = Math.max(1, Math.ceil(sorted.length / size));
  const current = Math.min(page, pageCount - 1);
  const pageRows = sorted.slice(current * size, current * size + size);
  const allOnPageSelected = pageRows.length > 0 && pageRows.every((r) => selected.includes(rowId(r)));

  const toggleSort = (id: string) =>
    setSort((prev) =>
      prev?.id !== id ? { id, dir: "asc" } : prev.dir === "asc" ? { id, dir: "desc" } : null,
    );

  if (loading) {
    return (
      <div className="space-y-2" aria-busy>
        <Skeleton className="h-10 w-full" />
        {Array.from({ length: 5 }).map((_, i) => (
          <Skeleton key={i} className="h-12 w-full" />
        ))}
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {bare ? null : (
      <div className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-2 sm:flex sm:flex-wrap">
        <div className="relative min-w-0 sm:w-64">
          <Search className="pointer-events-none absolute start-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" aria-hidden />
          <Input
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setPage(0);
            }}
            placeholder={tr(searchPlaceholder)}
            aria-label={tr(searchPlaceholder)}
            className="ps-9"
          />
        </div>
        <div className="flex shrink-0 items-center gap-2">
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="outline" size="sm" className="min-h-11" aria-label={tr("Columns")}>
                <SlidersHorizontal className="size-4" aria-hidden />
                <span className="hidden sm:inline">{tr("Columns")}</span>
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuLabel>{tr("Visible columns")}</DropdownMenuLabel>
              {columns.map((c) => (
                <DropdownMenuCheckboxItem
                  key={c.id}
                  checked={!hidden.includes(c.id)}
                  onCheckedChange={(checked) =>
                    setHidden((prev) => (checked ? prev.filter((id) => id !== c.id) : [...prev, c.id]))
                  }
                >
                  {tr(c.header)}
                </DropdownMenuCheckboxItem>
              ))}
            </DropdownMenuContent>
          </DropdownMenu>
          {onExport ? (
            <Button
              variant="outline"
              size="sm"
              className="min-h-11"
              aria-label={tr("Export")}
              onClick={() => onExport(sorted)}
            >
              <Download className="size-4" aria-hidden />
              <span className="hidden sm:inline">{tr("Export")}</span>
            </Button>
          ) : null}
        </div>
      </div>
      )}

      {bulkActions && selected.length > 0 ? (
        <div className="flex flex-wrap items-center gap-3 rounded-lg border border-primary/30 bg-primary/5 px-4 py-2 text-sm">
          <span className="font-medium">{selected.length} {tr("selected")}</span>
          <div className="flex flex-wrap gap-2">{bulkActions(selected, () => setSelected([]))}</div>
        </div>
      ) : null}

      {sorted.length === 0 && !bare ? (
        <EmptyState
          {...(emptyTitle ? { title: emptyTitle } : {})}
          {...(emptyBody ? { body: emptyBody } : {})}
          {...(emptyAction ? { action: emptyAction } : {})}
        />
      ) : (
        <>
          {/* Table on md+ */}
          <div className="hidden overflow-x-auto rounded-xl border border-border md:block">
            <table className="w-full min-w-full caption-bottom text-sm" data-testid={testId}>
              <caption className="sr-only">{caption}</caption>
              <thead className="bg-muted/40">
                <tr>
                  {bulkActions ? (
                    <th scope="col" className="w-10 px-3 py-2">
                      <Checkbox
                        aria-label={tr("Select all rows on this page")}
                        checked={allOnPageSelected}
                        onCheckedChange={(checked) =>
                          setSelected((prev) =>
                            checked
                              ? [...new Set([...prev, ...pageRows.map(rowId)])]
                              : prev.filter((id) => !pageRows.map(rowId).includes(id)),
                          )
                        }
                      />
                    </th>
                  ) : null}
                  {visible.map((c) => (
                    <th key={c.id} scope="col" className={cn("px-3 py-2 text-start font-medium", c.className)}
                      aria-sort={sort?.id === c.id ? (sort.dir === "asc" ? "ascending" : "descending") : "none"}
                    >
                      {c.value ? (
                        <button
                          type="button"
                          onClick={() => toggleSort(c.id)}
                          className="inline-flex items-center gap-1 rounded focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
                        >
                          {tr(c.header)}
                          {sort?.id === c.id ? (
                            sort.dir === "asc" ? (
                              <ArrowUp className="size-3.5" aria-hidden />
                            ) : (
                              <ArrowDown className="size-3.5" aria-hidden />
                            )
                          ) : (
                            <ArrowUpDown className="size-3.5 opacity-50" aria-hidden />
                          )}
                        </button>
                      ) : (
                        tr(c.header)
                      )}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {pageRows.map((row) => {
                  const id = rowId(row);
                  return (
                    <tr key={id} className={cn("border-t border-border hover:bg-muted/30", rowClassName?.(row))}>
                      {bulkActions ? (
                        <td className="px-3 py-2">
                          <Checkbox
                            aria-label={`${tr("Select row")} ${id}`}
                            checked={selected.includes(id)}
                            onCheckedChange={(checked) =>
                              setSelected((prev) => (checked ? [...prev, id] : prev.filter((s) => s !== id)))
                            }
                          />
                        </td>
                      ) : null}
                      {visible.map((c) => (
                        <td key={c.id} className={cn("px-3 py-2 align-middle", c.className)}>
                          {c.cell(row)}
                        </td>
                      ))}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          {/* Stacked cards below md */}
          <ul className="space-y-2 md:hidden">
            {pageRows.map((row) => {
              const id = rowId(row);
              return (
                <li key={id} className="rounded-xl border border-border bg-card p-4">
                  <dl className="space-y-2">
                    {visible.map((c) => (
                      <div key={c.id} className="grid grid-cols-[minmax(0,7rem)_minmax(0,1fr)] gap-2 text-sm">
                        <dt className="text-muted-foreground">{tr(c.header)}</dt>
                        <dd className="min-w-0 break-words">{c.cell(row)}</dd>
                      </div>
                    ))}
                  </dl>
                  {bulkActions ? (
                    <label className="mt-3 flex items-center gap-2 text-sm">
                      <Checkbox
                        checked={selected.includes(id)}
                        onCheckedChange={(checked) =>
                          setSelected((prev) => (checked ? [...prev, id] : prev.filter((s) => s !== id)))
                        }
                      />
                      {tr("Select")}
                    </label>
                  ) : null}
                </li>
              );
            })}
          </ul>

          {bare ? null : (
          <div className="flex flex-wrap items-center justify-between gap-2 text-sm text-muted-foreground">
            <p>
              {current * size + 1}–{Math.min(sorted.length, (current + 1) * size)} {tr("of")} {sorted.length}
            </p>
            <div className="flex items-center gap-2">
              <Button variant="outline" size="sm" className="min-h-11" disabled={current === 0} onClick={() => setPage(current - 1)}>
                {tr("Previous")}
              </Button>
              <span aria-live="polite">
                {tr("Page")} {current + 1} / {pageCount}
              </span>
              <Button
                variant="outline"
                size="sm"
                className="min-h-11"
                disabled={current >= pageCount - 1}
                onClick={() => setPage(current + 1)}
              >
                {tr("Next")}
              </Button>
            </div>
          </div>
          )}
        </>
      )}
    </div>
  );
}
