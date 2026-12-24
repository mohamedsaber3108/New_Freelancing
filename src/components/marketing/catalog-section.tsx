import type { ReactNode } from "react";

import { AnimatedGrid } from "@/components/marketplace/cards";
import { AsyncState, EmptyState, GridSkeleton, PartialDataBanner } from "@/components/states/state-views";
import type { Paginated } from "@/types";
import { useTr } from "@/i18n/provider";

interface CatalogSectionProps<T> {
  query: {
    isPending: boolean;
    isError: boolean;
    error: unknown;
    data: Paginated<T> | undefined;
    refetch: () => void;
  };
  limit?: number;
  columns?: 2 | 3 | 4;
  emptyTitle?: string;
  render: (item: T) => ReactNode;
  keyOf: (item: T) => string;
}

/** Shared list surface: loading, empty, error, partial and success in one place. */
export function CatalogSection<T>({
  query,
  limit,
  columns = 3,
  emptyTitle,
  render,
  keyOf,
}: CatalogSectionProps<T>) {
  const tr = useTr();
  return (
    <AsyncState
      query={query}
      skeleton={<GridSkeleton count={limit ?? 6} />}
      isEmpty={(page) => page.results.length === 0}
      empty={<EmptyState title={emptyTitle ?? tr("Nothing here yet")} />}
    >
      {(page) => {
        const items = limit ? page.results.slice(0, limit) : page.results;
        const partial = page.count > items.length && !limit;
        return (
          <div className="space-y-4">
            {partial ? <PartialDataBanner onRetry={query.refetch} /> : null}
            <AnimatedGrid columns={columns}>
              {items.map((item) => (
                <div key={keyOf(item)}>{render(item)}</div>
              ))}
            </AnimatedGrid>
          </div>
        );
      }}
    </AsyncState>
  );
}
