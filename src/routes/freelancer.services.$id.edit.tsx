import { createFileRoute, useNavigate } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { FreelancerShell } from "@/features/freelancer/kit";
import { ServiceForm } from "@/features/freelancer/service-form";
import { useFreelancerServiceDetail } from "@/hooks/use-freelancer";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/freelancer/services/$id/edit")({
  head: () =>
    meta("Edit service — USAM freelancer", "Update scope, packages, pricing and requirements for this service."),
  component: EditServicePage,
});

function EditServicePage() {
  const tr = useTr();
  const { id } = Route.useParams();
  const service = useFreelancerServiceDetail(id);
  const navigate = useNavigate();

  return (
    <FreelancerShell title={tr("Edit service")} description={tr("Changes go live only when you republish.")}>
      <AsyncState query={service} skeleton={<GridSkeleton count={2} />}>
        {(data) => (
          <ServiceForm
            mode="edit"
            service={data}
            onSaved={() => void navigate({ to: "/freelancer/services/$id", params: { id } })}
          />
        )}
      </AsyncState>
    </FreelancerShell>
  );
}
