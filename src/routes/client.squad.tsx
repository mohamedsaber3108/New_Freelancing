import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { SquadPage } from "@/features/buying/squad-page";

export const Route = createFileRoute("/client/squad")({
  head: () => meta("Build a squad — USAM client workspace", "One squad, one contract, one invoice."),
  component: SquadPage,
});
