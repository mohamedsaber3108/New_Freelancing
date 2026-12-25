import { Suspense, lazy, useEffect, useMemo, useState } from "react";
import { Link } from "@tanstack/react-router";
import { Sparkles, Wand2 } from "lucide-react";

import { Container, Section } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton, PartialDataBanner } from "@/components/states/state-views";
import { Panel, Text } from "@/design-system/primitives";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useDiscoverySearch } from "@/hooks/use-platform-data";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";
import type { DiscoveryFilters, ResultView, SearchMode } from "@/types/discovery";

import { SemanticFallbackBanner } from "./fallback-banner";
import { countActiveFilters, type MultiFilterKey } from "./filter-config";
import { DiscoveryResultCard } from "./result-card";
import { DiscoverySearchBar } from "./search-bar";
import { ShowMore } from "./show-more";
import { useDiscoveryStore } from "@/stores/discovery-store";
import { useTr } from "@/i18n/provider";

// Loaded only when shown (spec 14 task 7): the filter sidebar on wide screens, the filter drawer
// when it is first opened, the compare tray once something is added to it. A phone that never
// opens the filters does not download the checkbox, slider and drawer code.
const DiscoveryFilterSidebar = lazy(() =>
  import("./filter-panel").then((mod) => ({ default: mod.DiscoveryFilterSidebar })),
);
const DiscoveryFilterDrawer = lazy(() =>
  import("./filter-panel").then((mod) => ({ default: mod.DiscoveryFilterDrawer })),
);
const CompareTray = lazy(() =>
  import("./compare-tray").then((mod) => ({ default: mod.CompareTray })),
);

const WIDE = "(min-width: 1024px)";

/** True once the viewport is at least `lg` (after mount; false on the server). */
function useWideScreen() {
  const [wide, setWide] = useState(false);
  useEffect(() => {
    const media = window.matchMedia(WIDE);
    const update = () => setWide(media.matches);
    update();
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, []);
  return wide;
}

export function DiscoveryExperience({
  mode,
  title,
  description,
  lockMode = false,
  initialQuery = "",
}: {
  mode: SearchMode;
  title: string;
  description: string;
  lockMode?: boolean;
  initialQuery?: string;
}) {
  const tr = useTr();
  const [filters, setFilters] = useState<DiscoveryFilters>({
    mode,
    query: initialQuery,
    intelligence: "semantic",
    sort: "match",
  });
  const [view, setView] = useState<ResultView>("grid");
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [drawerUsed, setDrawerUsed] = useState(false);
  const wide = useWideScreen();
  const comparing = useDiscoveryStore((s) => s.compare.length > 0);

  const query = useDiscoverySearch(filters);
  const activeCount = useMemo(() => countActiveFilters(filters), [filters]);

  // A suggestion to change a filter is only useful when the visitor set that filter.
  const fallbacks = (query.data?.fallbacks ?? []).filter(({ kind }) => {
    if (kind === "budget") return typeof filters.maxPrice === "number";
    if (kind === "timeline") return Boolean(filters.deliverySpeed?.length);
    if (kind === "location") return Boolean(filters.country?.length || filters.timezone?.length);
    if (kind === "team") return typeof filters.maxTeamSize === "number";
    return true;
  });

  const toggleMulti = (key: MultiFilterKey, value: string) =>
    setFilters((prev) => {
      const current = (prev[key] as string[] | undefined) ?? [];
      const next = current.includes(value)
        ? current.filter((entry) => entry !== value)
        : [...current, value];
      return { ...prev, [key]: next };
    });

  const setNumber = (key: "minRating" | "maxPrice" | "maxTeamSize", value: number | undefined) =>
    setFilters((prev) => ({ ...prev, [key]: value }));

  const resetFilters = () =>
    setFilters((prev) => ({
      mode: prev.mode,
      query: prev.query ?? "",
      intelligence: prev.intelligence ?? "semantic",
      sort: prev.sort ?? "match",
    }));

  const filterProps = {
    filters,
    activeCount,
    onToggle: toggleMulti,
    onNumber: setNumber,
    onReset: resetFilters,
  };

  return (
    <>
      <Section className="pb-24">
        <Container>
          <div className="mb-6 max-w-2xl space-y-2">
            <Badge variant="secondary" className="gap-1">
              <Sparkles className="size-3" aria-hidden />
              {tr("AI-ranked discovery")}
            </Badge>
            <h1 className="text-3xl font-semibold tracking-[-0.02em] sm:text-4xl">{tr(title)}</h1>
            <Text className="text-muted-foreground">{tr(description)}</Text>
          </div>

          <DiscoverySearchBar
            filters={filters}
            view={view}
            activeFilterCount={activeCount}
            onQueryChange={(value) => setFilters((prev) => ({ ...prev, query: value }))}
            onModeChange={(next) =>
              lockMode ? undefined : setFilters((prev) => ({ ...prev, mode: next }))
            }
            onIntelligenceChange={(value) =>
              setFilters((prev) => ({ ...prev, intelligence: value }))
            }
            onSortChange={(value) => setFilters((prev) => ({ ...prev, sort: value }))}
            onViewChange={setView}
            onOpenFilters={() => {
              setDrawerUsed(true);
              setDrawerOpen(true);
            }}
          />

          {filters.mode === "services" ? (
            <QuickDeliveryFilter
              value={filters.maxDeliveryDays}
              onChange={(days) => setFilters((prev) => ({ ...prev, maxDeliveryDays: days }))}
            />
          ) : null}

          <div className="mt-6 flex gap-8">
            {wide ? (
              <Suspense fallback={<div className="hidden w-72 shrink-0 lg:block" />}>
                <DiscoveryFilterSidebar {...filterProps} />
              </Suspense>
            ) : (
              // Keeps the column width on wide screens until the sidebar is mounted.
              <div className="hidden w-72 shrink-0 lg:block" />
            )}
            {drawerUsed ? (
              <Suspense fallback={null}>
                <DiscoveryFilterDrawer
                  {...filterProps}
                  open={drawerOpen}
                  onOpenChange={setDrawerOpen}
                />
              </Suspense>
            ) : null}

            <div className="min-w-0 flex-1 space-y-4">
              {query.isFetching && !query.isPending ? (
                <PartialDataBanner onRetry={() => query.refetch()} />
              ) : null}

              <AsyncState query={query} skeleton={<GridSkeleton count={6} />}>
                {(data) => (
                  <div className="space-y-5">
                    {data.interpretation ? (
                      <Panel className="flex gap-3 p-4">
                        <Wand2 className="mt-0.5 size-4 shrink-0 text-primary" aria-hidden />
                        <p className="text-sm text-muted-foreground">{data.interpretation}</p>
                      </Panel>
                    ) : null}

                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="text-sm text-muted-foreground">
                        {data.total}{" "}{tr("of")}{" "}{data.totalInMode}{" "}{tr("results")}
                      </p>
                      {data.relaxedFilters.length > 0 ? (
                        <p className="text-xs text-warning">
                          {tr("No exact match — relaxed")}{" "}{data.relaxedFilters.join(", ")}{" "}{tr("to keep you moving.")}
                        </p>
                      ) : null}
                    </div>

                    {data.mode_fallback ? <SemanticFallbackBanner /> : null}

                    {data.items.length > 0 ? (
                      <div
                        className={cn(
                          "reveal-in",
                          "grid gap-4",
                          view === "grid" && "sm:grid-cols-2 2xl:grid-cols-3",
                          view === "list" && "grid-cols-1",
                          view === "compact" && "grid-cols-1 gap-2",
                        )}
                      >
                        {data.items.map((item) => (
                          <DiscoveryResultCard key={item.id} item={item} view={view} />
                        ))}
                      </div>
                    ) : null}

                    <ShowMore
                      key={`${JSON.stringify(filters)}:${query.isPlaceholderData}`}
                      filters={filters}
                      first={data}
                      view={view}
                      gridClassName={cn(
                        "grid gap-4",
                        view === "grid" && "sm:grid-cols-2 2xl:grid-cols-3",
                        view === "list" && "grid-cols-1",
                        view === "compact" && "grid-cols-1 gap-2",
                      )}
                    />

                    {data.totalInMode === 0 ? (
                      <OpeningMarket />
                    ) : fallbacks.length > 0 ? (
                      <Panel className="space-y-4 p-5">
                        <div>
                          <p className="text-sm font-semibold">
                            {tr("No exact match — here is the way forward")}
                          </p>
                          <Text className="text-sm text-muted-foreground">
                            {tr("Discovery never ends in a dead end. Pick a path and we re-run the match.")}
                          </Text>
                        </div>
                        <div className="grid gap-3 sm:grid-cols-2">
                          {fallbacks.map((fallback) => (
                            <div
                              key={fallback.id}
                              className="rounded-xl border border-border bg-card p-4"
                            >
                              <p className="text-sm font-medium">{tr(fallback.label)}</p>
                              <p className="mt-1 text-xs text-muted-foreground">{tr(fallback.body)}</p>
                              <Button
                                variant="outline"
                                size="sm"
                                className="mt-3"
                                onClick={() => {
                                  if (fallback.kind === "budget") setNumber("maxPrice", undefined);
                                  else if (fallback.kind === "location")
                                    setFilters((prev) => ({ ...prev, country: [], timezone: [] }));
                                  else if (fallback.kind === "timeline")
                                    setFilters((prev) => ({ ...prev, deliverySpeed: [] }));
                                  else if (fallback.kind === "team")
                                    setFilters((prev) => ({ ...prev, mode: "teams" }));
                                  else if (fallback.kind === "managed")
                                    setFilters((prev) => ({ ...prev, mode: "solutions" }));
                                  else if (fallback.kind === "expert")
                                    setFilters((prev) => ({ ...prev, mode: "experts" }));
                                  else resetFilters();
                                }}
                              >
                                {fallback.kind === "sourcing" ? tr("Request sourcing") : tr("Apply")}
                              </Button>
                            </div>
                          ))}
                        </div>
                      </Panel>
                    ) : null}
                  </div>
                )}
              </AsyncState>
            </div>
          </div>
        </Container>
      </Section>
      {comparing ? (
        <Suspense fallback={null}>
          <CompareTray />
        </Suspense>
      ) : null}
    </>
  );
}

/** A category with nobody in it yet: say so, and offer the two useful next steps. */
function OpeningMarket() {
  const { tr } = useI18n();
  return (
    <Panel className="space-y-4 p-6">
      <div className="space-y-1">
        <p className="text-base font-semibold">{tr("This category is opening now")}</p>
        <Text className="text-sm text-muted-foreground">
          {tr("Nobody is listed here yet. Describe what you need, or join as one of the first freelancers.")}
        </Text>
      </div>
      <div className="flex flex-wrap gap-2">
        <Button asChild size="sm">
          <Link to="/explore">{tr("Describe your need")}</Link>
        </Button>
        <Button asChild size="sm" variant="outline">
          <Link to="/for-freelancers">{tr("Join as a freelancer")}</Link>
        </Button>
      </div>
    </Panel>
  );
}

/** Quick Services (Spec 11 req 2.2): fixed-price small tasks delivered within 24 or 48 hours. */
function QuickDeliveryFilter({
  value,
  onChange,
}: {
  value: number | undefined;
  onChange: (days: number | undefined) => void;
}) {
  const { tr } = useI18n();
  const options: { days: number | undefined; label: string }[] = [
    { days: undefined, label: tr("Any delivery time") },
    { days: 1, label: tr("Within 24 hours") },
    { days: 2, label: tr("Within 48 hours") },
  ];
  return (
    <div
      className="mt-4 flex flex-wrap items-center gap-2"
      role="group"
      aria-label={tr("Delivery time")}
    >
      <span className="text-sm text-muted-foreground">{tr("Quick Services")}:</span>
      {options.map((o) => (
        <Button
          key={o.label}
          size="sm"
          variant={value === o.days ? "default" : "outline"}
          aria-pressed={value === o.days}
          onClick={() => onChange(o.days)}
        >
          {tr(o.label)}
        </Button>
      ))}
    </div>
  );
}
