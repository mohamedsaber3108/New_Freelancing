import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { PrivatePoolPage } from "@/features/business/business-os";

export const Route = createFileRoute("/business/private-talent")({
  head: () => meta("Private talent pool — USAM business", "Providers your organization prefers, shown first in search."),
  component: () => <PrivatePoolPage persona="business" />,
});
