import { createFileRoute } from "@tanstack/react-router";
import { zodValidator, fallback } from "@tanstack/zod-adapter";
import { z } from "zod";

import { CTABanner, meta } from "@/components/marketing/page-kit";
import { DiscoveryExperience } from "@/features/discovery/discovery-page";
import { PublicShell } from "@/layouts/public-shell";
import type { SearchMode } from "@/types/discovery";

const searchSchema = z.object({
  q: fallback(z.string(), "").default(""),
  mode: fallback(z.string(), "talent").default("talent"),
});

export const Route = createFileRoute("/search")({
  validateSearch: zodValidator(searchSchema),
  head: () =>
    meta(
      "Search — talent, services, solutions, teams and experts in one place",
      "One search across every way of getting work done. Describe the outcome you need and compare people, services, solutions, teams and experts side by side.",
    ),
  component: SearchPage,
});

const modes: SearchMode[] = ["talent", "services", "solutions", "teams", "experts"];

function SearchPage() {
  const { q, mode } = Route.useSearch();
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
