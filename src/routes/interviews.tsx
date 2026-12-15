import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { InterviewsPage } from "@/features/buying/interviews-page";

export const Route = createFileRoute("/interviews")({
  head: () => meta("Interviews — USAM", "Offer times, pick one, add a meeting link."),
  component: InterviewsPage,
});
