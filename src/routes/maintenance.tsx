import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { ErrorPage } from "@/components/states/error-pages";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/maintenance")({
  head: () =>
    meta("Scheduled maintenance — Ovria", "Part of the platform is briefly read-only while we upgrade.", {
      noindex: true,
    }),
  component: () => (
    <PublicShell>
      <ErrorPage kind="maintenance" />
    </PublicShell>
  ),
});
