import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { InvitedEstimates } from "@/features/buying/estimate-panel";
import { FreelancerShell } from "@/features/freelancer/kit";

export const Route = createFileRoute("/freelancer/estimates")({
  head: () => meta("Estimates — USAM freelancer", "Send a price estimate for a solution."),
  component: () => (
    <FreelancerShell title="Estimates" description="Estimates you were asked to send.">
      <InvitedEstimates />
    </FreelancerShell>
  ),
});
