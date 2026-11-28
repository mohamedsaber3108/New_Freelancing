import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { AdminShell } from "@/features/admin/admin-shell";

/** Layout route for /admin/*. The guard and the shell live in AdminShell. */
export const Route = createFileRoute("/admin")({
  head: () => meta("Admin console — USAM", "USAM staff console.", { noindex: true }),
  component: AdminShell,
});
