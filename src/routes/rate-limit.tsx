import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { ErrorPage } from "@/components/states/error-pages";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/rate-limit")({
  head: () =>
    meta("Too many attempts — Ovria", "You've hit the safety limit for this action. Try again shortly.", {
      noindex: true,
    }),
  component: () => (
    <PublicShell>
      <ErrorPage kind="rate-limit" />
    </PublicShell>
  ),
});
