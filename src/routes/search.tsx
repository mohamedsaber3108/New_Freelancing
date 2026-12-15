import { createFileRoute } from "@tanstack/react-router";

import { CTABanner, meta } from "@/components/marketing/page-kit";
import { DiscoveryExperience } from "@/features/discovery/discovery-page";
import { PublicShell } from "@/layouts/public-shell";
import type { SearchMode } from "@/types/discovery";

/** Same rule the zod schema had (a string, else the default), without shipping zod in the main bundle. */
const text = (value: unknown, fallback: string) => (typeof value === "string" ? value : fallback);
const validateSearchParams = (search: Record<string, unknown>): { q?: string; mode?: string } => ({
  q: text(search["q"], ""),
  mode: text(search["mode"], "talent"),
});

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
  const { q = "", mode = "talent" } = Route.useSearch();
  const safeMode = modes.includes(mode as SearchMode) ? (mode as SearchMode) : "talent";

  return (
    <PublicShell>
      <DiscoveryExperience
        key={`${safeMode}-${q}`}
        mode={safeMode}
        initialQuery={q.slice(0, 200)}
        title="What are you trying to accomplish?"
        description="One search across talent, services, solutions, teams and experts. Switch the mode and the ranking, filters and evidence change with it."
      />
      <CTABanner />
    </PublicShell>
  );
}
