import { useState } from "react";

import { Button } from "@/components/ui/button";
import { useI18n } from "@/i18n/provider";
import { discoveryService } from "@/services";
import type {
  DiscoveryFilters,
  DiscoveryItem,
  DiscoveryResponse,
  ResultView,
} from "@/types/discovery";
import { cn } from "@/lib/utils";

import { DiscoveryResultCard } from "./result-card";

const TEXT = {
  en: {
    more: "Show more",
    loading: "Loading…",
    error: "Could not load more results. Try again.",
    capped: (n: number) => `Showing the first ${n} results, refine your search.`,
  },
  ar: {
    more: "عرض المزيد",
    loading: "جارٍ التحميل…",
    error: "تعذّر تحميل المزيد من النتائج. حاول مرة أخرى.",
    capped: (n: number) => `يتم عرض أول ${n} نتيجة، حسّن بحثك للحصول على نتائج أدق.`,
  },
} as const;

/**
 * Pages 2+ of a search. The API returns one page (20) plus `hasMore` and `capped`.
 * The parent keys this component by the filters, so a new search resets the loaded pages.
 */
export function ShowMore({
  filters,
  first,
  view,
  gridClassName,
}: {
  filters: DiscoveryFilters;
  first: DiscoveryResponse;
  view: ResultView;
  gridClassName: string;
}) {
  const { locale } = useI18n();
  const t = TEXT[locale === "ar" ? "ar" : "en"];
  const [extra, setExtra] = useState<DiscoveryItem[]>([]);
  const [page, setPage] = useState(first.page ?? 1);
  const [hasMore, setHasMore] = useState(Boolean(first.hasMore));
  const [capped, setCapped] = useState(Boolean(first.capped));
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  const loadNext = async () => {
    setBusy(true);
    setFailed(false);
    try {
      const next = await discoveryService.search({ ...filters, page: page + 1 });
      const seen = new Set([...first.items, ...extra].map((item) => item.id));
      setExtra((prev) => [...prev, ...next.items.filter((item) => !seen.has(item.id))]);
      setPage(next.page ?? page + 1);
      setHasMore(Boolean(next.hasMore));
      setCapped(Boolean(next.capped));
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      {extra.length > 0 ? (
        <div className={cn(gridClassName)}>
          {extra.map((item) => (
            <DiscoveryResultCard key={item.id} item={item} view={view} />
          ))}
        </div>
      ) : null}
      {hasMore ? (
        <div className="flex flex-col items-center gap-2">
          <Button
            type="button"
            variant="outline"
            onClick={loadNext}
            disabled={busy}
            aria-busy={busy}
          >
            {busy ? t.loading : t.more}
          </Button>
          {failed ? (
            <p role="alert" className="text-sm text-destructive">
              {t.error}
            </p>
          ) : null}
        </div>
      ) : null}
      {capped ? (
        <p role="status" className="text-center text-sm text-muted-foreground">
          {t.capped(first.total)}
        </p>
      ) : null}
    </>
  );
}
