import { useEffect, useState } from "react";
import { Search, Sparkles, SlidersHorizontal, LayoutGrid, List, Rows3 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";
import type {
  DiscoveryFilters,
  ResultView,
  SearchIntelligence,
  SearchMode,
} from "@/types/discovery";

import { searchModes, sortOptions } from "./filter-config";
import { useTr } from "@/i18n/provider";

const intelligenceModes: { value: SearchIntelligence; label: string }[] = [
  { value: "keyword", label: "Keyword" },
  { value: "semantic", label: "Semantic" },
  { value: "ai", label: "AI search" },
];

export function DiscoverySearchBar({
  filters,
  view,
  activeFilterCount,
  onQueryChange,
  onModeChange,
  onIntelligenceChange,
  onSortChange,
  onViewChange,
  onOpenFilters,
}: {
  filters: DiscoveryFilters;
  view: ResultView;
  activeFilterCount: number;
  onQueryChange: (value: string) => void;
  onModeChange: (mode: SearchMode) => void;
  onIntelligenceChange: (value: SearchIntelligence) => void;
  onSortChange: (value: NonNullable<DiscoveryFilters["sort"]>) => void;
  onViewChange: (value: ResultView) => void;
  onOpenFilters: () => void;
}) {
  const tr = useTr();
  const [draft, setDraft] = useState(filters.query ?? "");

  useEffect(() => {
    setDraft(filters.query ?? "");
  }, [filters.query]);

  const placeholder =
    searchModes.find((m) => m.value === filters.mode)?.placeholder ??
    "What are you trying to accomplish?";

  const views: { value: ResultView; label: string; icon: typeof LayoutGrid }[] = [
    { value: "grid", label: tr("Grid view"), icon: LayoutGrid },
    { value: "list", label: tr("List view"), icon: List },
    { value: "compact", label: tr("Compact view"), icon: Rows3 },
  ];

  return (
    <div className="sticky top-16 z-30 -mx-4 border-b border-border bg-background/85 px-4 py-3 backdrop-blur-xl sm:mx-0 sm:rounded-lg sm:border sm:px-4">
      <form
        className="flex flex-col gap-3"
        onSubmit={(event) => {
          event.preventDefault();
          onQueryChange(draft);
        }}
      >
        <div className="flex flex-col gap-2 sm:flex-row">
          <div className="relative flex-1">
            <Search
              className="pointer-events-none absolute start-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground"
              aria-hidden
            />
            <Input
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              placeholder={placeholder}
              aria-label={tr("Search")}
              className="h-11 ps-9"
            />
          </div>
          <div className="flex gap-2">
            <Button type="submit" className="h-11 flex-1 sm:flex-none">
              <Sparkles className="size-4" aria-hidden />
              {tr("Search")}
            </Button>
            <Button
              type="button"
              variant="outline"
              className="h-11 lg:hidden"
              onClick={onOpenFilters}
            >
              <SlidersHorizontal className="size-4" aria-hidden />
              {tr("Filters")}
              {activeFilterCount > 0 ? (
                <Badge variant="secondary" className="ms-1">
                  {activeFilterCount}
                </Badge>
              ) : null}
            </Button>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div
            role="tablist"
            aria-label={tr("Search mode")}
            className="flex flex-wrap gap-1 rounded-full bg-muted p-1"
          >
            {searchModes.map((mode) => (
              <button
                key={mode.value}
                type="button"
                role="tab"
                aria-selected={filters.mode === mode.value}
                onClick={() => onModeChange(mode.value)}
                className={cn(
                  "focus-ring rounded-full px-3 py-1.5 text-xs font-medium transition-colors",
                  filters.mode === mode.value
                    ? "bg-card text-foreground shadow-sm"
                    : "text-muted-foreground hover:text-foreground",
                )}
              >
                {tr(mode.label)}
              </button>
            ))}
          </div>

          <div className="flex gap-1 rounded-full border border-border p-1">
            {intelligenceModes.map((mode) => (
              <button
                key={mode.value}
                type="button"
                aria-pressed={(filters.intelligence ?? "keyword") === mode.value}
                onClick={() => onIntelligenceChange(mode.value)}
                className={cn(
                  "focus-ring rounded-full px-2.5 py-1 text-xs transition-colors",
                  (filters.intelligence ?? "keyword") === mode.value
                    ? "bg-primary/10 text-primary"
                    : "text-muted-foreground hover:text-foreground",
                )}
              >
                {tr(mode.label)}
              </button>
            ))}
          </div>

          <div className="ms-auto flex items-center gap-2">
            {/* Native select: keyboard, screen reader and mobile pickers work without the select
                widget library on the catalog pages (spec 14 task 7). */}
            <select
              value={filters.sort ?? "match"}
              onChange={(event) =>
                onSortChange(event.target.value as NonNullable<DiscoveryFilters["sort"]>)
              }
              aria-label={tr("Sort results")}
              className="h-9 w-[168px] cursor-pointer rounded-md border border-input bg-transparent px-3 text-sm shadow-sm focus:outline-none focus:ring-1 focus:ring-ring"
            >
              {sortOptions.map((option) => (
                <option key={option.value} value={option.value}>
                  {tr(option.label)}
                </option>
              ))}
            </select>

            <div className="hidden gap-1 rounded-lg border border-border p-1 sm:flex">
              {views.map((item) => (
                <button
                  key={item.value}
                  type="button"
                  aria-label={tr(item.label)}
                  aria-pressed={view === item.value}
                  onClick={() => onViewChange(item.value)}
                  className={cn(
                    "focus-ring rounded-md p-1.5 transition-colors",
                    view === item.value
                      ? "bg-muted text-foreground"
                      : "text-muted-foreground hover:text-foreground",
                  )}
                >
                  <item.icon className="size-4" aria-hidden />
                </button>
              ))}
            </div>
          </div>
        </div>
      </form>
    </div>
  );
}
