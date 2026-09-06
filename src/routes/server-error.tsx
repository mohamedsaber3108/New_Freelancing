import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { ErrorPage } from "@/components/states/error-pages";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/server-error")({
  head: () =>
    meta("Something went wrong — Ovria", "The request didn't complete. Retry or contact support.", {
      noindex: true,
    }),
  component: () => (
    <PublicShell>
      <ErrorPage kind="server" />
    </PublicShell>
  ),
});
