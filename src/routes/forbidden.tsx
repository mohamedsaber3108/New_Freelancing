import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { ErrorPage } from "@/components/states/error-pages";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/forbidden")({
  head: () =>
    meta("Access denied — Ovria", "You don't have permission to open this area of the platform.", {
      noindex: true,
    }),
  component: () => (
    <PublicShell>
      <ErrorPage kind="forbidden" />
    </PublicShell>
  ),
});
