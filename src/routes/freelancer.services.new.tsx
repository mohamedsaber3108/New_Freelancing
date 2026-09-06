import { createFileRoute, useNavigate } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { FreelancerShell } from "@/features/freelancer/kit";
import { ServiceForm } from "@/features/freelancer/service-form";

export const Route = createFileRoute("/freelancer/services/new")({
  head: () =>
    meta(
      "Create a service — Ovria freelancer",
      "Turn what you do into a productised service with packages, pricing intelligence and clear requirements.",
    ),
  component: NewServicePage,
});

function NewServicePage() {
  const navigate = useNavigate();
  return (
    <FreelancerShell title="Create a service" description="Scope it once, sell it many times.">
      <ServiceForm
        mode="create"
        onSaved={(saved) => void navigate({ to: "/freelancer/services/$id", params: { id: saved.id } })}
      />
    </FreelancerShell>
  );
}
