import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { DisputesView } from "@/features/org/disputes";

export const Route = createFileRoute("/client/disputes")({
  head: () => meta("Disputes — Ovria client workspace", "Raise, track and resolve disputes with a neutral reviewer."),
  component: () => <DisputesView persona="client" />,
});
