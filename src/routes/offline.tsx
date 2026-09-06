import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { ErrorPage } from "@/components/states/error-pages";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/offline")({
  head: () =>
    meta("You're offline — Ovria", "We couldn't reach the platform. Check your connection and retry.", {
      noindex: true,
    }),
  component: () => (
    <PublicShell>
      <ErrorPage kind="network" />
    </PublicShell>
  ),
});
