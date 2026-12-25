import { createFileRoute } from "@tanstack/react-router";

import { CTABanner, meta } from "@/components/marketing/page-kit";
import { validateSearchParams } from "@/features/discovery/search-params";
import { DiscoveryExperience } from "@/features/discovery/discovery-page";
import { PublicShell } from "@/layouts/public-shell";
import type { SearchMode } from "@/types/discovery";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/search")({
  validateSearch: validateSearchParams,
  head: () =>
    meta(
      "Search — talent, services, solutions, teams and experts in one place",
      "One search across every way of getting work done. Describe the outcome you need and compare people, services, solutions, teams and experts side by side.",
    ),
  component: SearchPage,
});

const modes: SearchMode[] = ["talent", "services", "solutions", "teams", "experts"];

function SearchPage() {
  const tr = useTr();
  const { q = "", mode = "talent" } = Route.useSearch();
  const safeMode = modes.includes(mode as SearchMode) ? (mode as SearchMode) : "talent";

  return (
    <PublicShell>
      <DiscoveryExperience
        key={`${safeMode}-${q}`}
        mode={safeMode}
        initialQuery={q.slice(0, 200)}
        title={tr("What are you trying to accomplish?")}
        description={tr("One search across talent, services, solutions, teams and experts. Switch the mode and the ranking, filters and evidence change with it.")}
      />
      <CTABanner />
    </PublicShell>
  );
}
