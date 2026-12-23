import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { PartyDisputesView } from "@/features/trust/disputes";

export const Route = createFileRoute("/client/disputes")({
  head: () => meta("Disputes — USAM client workspace", "Raise, track and resolve disputes with a neutral reviewer."),
  component: () => <PartyDisputesView persona="client" />,
});
