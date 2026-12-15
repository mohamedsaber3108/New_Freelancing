import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { PrivatePoolPage } from "@/features/business/business-os";

export const Route = createFileRoute("/enterprise/talent-pools")({
  head: () => meta("Private talent pool — USAM enterprise", "Providers your organization prefers, shown first in search."),
  component: () => <PrivatePoolPage persona="enterprise" />,
});
