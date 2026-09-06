import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { IntegrationsView } from "@/features/org/integrations";

export const Route = createFileRoute("/enterprise/integrations")({
  head: () => meta("Integrations — Ovria enterprise workforce", "Connect HR, finance, identity and collaboration systems."),
  component: () => <IntegrationsView persona="enterprise" />,
});
