import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { ConsultationsPage } from "@/features/buying/consultations-page";

export const Route = createFileRoute("/freelancer/consultations")({
  head: () => meta("Consultations — USAM freelancer", "Publish slots and finish sessions."),
  component: ConsultationsPage,
});
