import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { ConsultationsPage } from "@/features/buying/consultations-page";

export const Route = createFileRoute("/client/consultations")({
  head: () => meta("Consultations — USAM client workspace", "Diagnosis sessions and what they turned into."),
  component: ConsultationsPage,
});
