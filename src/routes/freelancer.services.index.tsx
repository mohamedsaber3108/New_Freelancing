import { createFileRoute, Link } from "@tanstack/react-router";
import { MoneyAmount } from "@/design-system/money-amount";
import { Plus } from "lucide-react";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Panel } from "@/design-system/primitives";
import { ModerationNotice } from "@/features/freelancer/moderation-notice";
import { servicePillStatus } from "@/features/freelancer/service-pill-status";
import { FreelancerShell, KeyValue, StatusPill, money } from "@/features/freelancer/kit";
import { useFreelancerServices } from "@/hooks/use-freelancer";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/freelancer/services/")({
  head: () =>
    meta(
      "Your services — USAM freelancer",
      "Productised services with packages, pricing, requirements and performance, all in one place.",
    ),
  component: ServicesPage,
});

function ServicesPage() {
  const tr = useTr();
  const services = useFreelancerServices();
  return (
    <FreelancerShell
      title={tr("Services")}
      description={tr("Package what you do so clients can buy it without a negotiation.")}
      actions={
        <Button asChild size="sm">
          <Link to="/freelancer/services/new">
            <Plus className="size-4" aria-hidden />
            {tr("New service")}
          </Link>
        </Button>
      }
    >
      <AsyncState
        query={services}
        skeleton={<GridSkeleton count={3} />}
        isEmpty={(data) => data.results.length === 0}
      >
        {(data) => (
          <div className="grid gap-4 lg:grid-cols-2">
            {data.results.map((service) => (
              <Panel key={service.id} className="space-y-4">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <Link
                      to="/freelancer/services/$id"
                      params={{ id: service.id }}
                      className="text-base font-semibold hover:underline"
                    >
                      {tr(service.title)}
                    </Link>
                    <p className="text-sm text-muted-foreground">{tr(service.category)}</p>
                  </div>
                  <StatusPill status={servicePillStatus(service)} />
                </div>
                <ModerationNotice service={service} />
                <p className="text-sm text-muted-foreground">{tr(service.description)}</p>
                <div className="flex flex-wrap gap-2">
                  {service.skills.slice(0, 5).map((skill) => (
                    <Badge key={skill} variant="outline">
                      {tr(skill)}
                    </Badge>
                  ))}
                </div>
                <KeyValue
                  items={[
                    { label: "From", value: <MoneyAmount amount={Math.min(...service.packages.map((p) => p.price))} currency="USD" maximumFractionDigits={0} /> },
                    { label: "Orders", value: `${service.stats.orders}` },
                    { label: "Conversion", value: `${service.stats.conversionPct}%` },
                    { label: "Rating", value: `${service.stats.rating}★` },
                  ]}
                />
                <div className="flex gap-2">
                  <Button asChild size="sm" variant="outline">
                    <Link to="/freelancer/services/$id" params={{ id: service.id }}>
                      {tr("View")}
                    </Link>
                  </Button>
                  <Button asChild size="sm" variant="ghost">
                    <Link to="/freelancer/services/$id/edit" params={{ id: service.id }}>
                      {tr("Edit")}
                    </Link>
                  </Button>
                </div>
              </Panel>
            ))}
          </div>
        )}
      </AsyncState>
    </FreelancerShell>
  );
}
