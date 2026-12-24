import { createFileRoute, useNavigate } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { FreelancerShell } from "@/features/freelancer/kit";
import { TEMPLATE_TEXT } from "@/features/freelancer/launchpad-text";
import { ServiceForm } from "@/features/freelancer/service-form";
import { useI18n } from "@/i18n/provider";

export const Route = createFileRoute("/freelancer/services/new")({
  head: () =>
    meta(
      "Create a service — USAM freelancer",
      "Turn what you do into a productised service with packages, pricing intelligence and clear requirements.",
    ),
  component: NewServicePage,
});

function NewServicePage() {
  const navigate = useNavigate();
  const { tr } = useI18n();
  // Opened from the Junior Launchpad: ?template=<id> starts the form from a template.
  const id = typeof window === "undefined" ? null : new URLSearchParams(window.location.search).get("template");
  const text = id ? TEMPLATE_TEXT[id] : undefined;
  return (
    <FreelancerShell title={tr("Create a service")} description={tr("Scope it once, sell it many times.")}>
      <ServiceForm
        mode="create"
        {...(text ? { starter: { title: tr(text.title), description: tr(text.body) } } : {})}
        onSaved={(saved) => void navigate({ to: "/freelancer/services/$id", params: { id: saved.id } })}
      />
    </FreelancerShell>
  );
}
