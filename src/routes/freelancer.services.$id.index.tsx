import { MoneyAmount } from "@/design-system/money-amount";
import { createFileRoute, Link } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Panel, StatCard } from "@/design-system/primitives";
import { ModerationNotice } from "@/features/freelancer/moderation-notice";
import { servicePillStatus } from "@/features/freelancer/service-pill-status";
import { Bullets, FreelancerShell, KeyValue, Section, StatusPill, money } from "@/features/freelancer/kit";
import { useFreelancerServiceDetail } from "@/hooks/use-freelancer";

export const Route = createFileRoute("/freelancer/services/$id/")({
  head: () => meta("Service — USAM freelancer", "Packages, add-ons, requirements, FAQ and performance for this service."),
  component: ServiceDetailPage,
});

function ServiceDetailPage() {
  const { id } = Route.useParams();
  const service = useFreelancerServiceDetail(id);

  return (
    <FreelancerShell
      title="Service"
      description="How clients see it, and how it performs."
      actions={
        <Button asChild size="sm" variant="outline">
          <Link to="/freelancer/services/$id/edit" params={{ id }}>
            Edit service
          </Link>
        </Button>
      }
    >
      <AsyncState query={service} skeleton={<GridSkeleton count={3} />}>
        {(data) => (
          <div className="space-y-8">
            <Panel className="space-y-3">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-xl font-semibold">{data.title}</h2>
                <StatusPill status={servicePillStatus(data)} />
                <Badge variant="secondary">{data.category}</Badge>
              </div>
              <ModerationNotice service={data} />
              <p className="text-sm text-muted-foreground">{data.description}</p>
              <div className="flex flex-wrap gap-2">
                {data.skills.map((skill) => (
                  <Badge key={skill} variant="outline">
                    {skill}
                  </Badge>
                ))}
              </div>
            </Panel>

            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <StatCard label="Views" value={`${data.stats.views}`} />
              <StatCard label="Orders" value={`${data.stats.orders}`} />
              <StatCard label="Conversion" value={`${data.stats.conversionPct}%`} />
              <StatCard label="Rating" value={`${data.stats.rating}★`} />
            </div>

            <Section title="Packages">
              <div className="grid gap-4 md:grid-cols-3">
                {data.packages.map((pkg) => (
                  <Panel key={pkg.id} className="space-y-3">
                    <div className="flex items-baseline justify-between">
                      <h3 className="font-semibold">{pkg.name}</h3>
                      <span className="text-lg font-semibold text-primary"><MoneyAmount amount={pkg.price} currency={"USD"} maximumFractionDigits={0} /></span>
                    </div>
                    <KeyValue
                      items={[
                        { label: "Delivery", value: `${pkg.deliveryDays} days` },
                        { label: "Revisions", value: `${pkg.revisions}` },
                      ]}
                    />
                    <Bullets items={pkg.includes} />
                  </Panel>
                ))}
              </div>
            </Section>

            <div className="grid gap-6 lg:grid-cols-2">
              <Section title="Deliverables">
                <Panel>
                  <Bullets items={data.deliverables} />
                </Panel>
              </Section>
              <Section title="What you need from the client">
                <Panel>
                  <Bullets items={data.requirements} />
                </Panel>
              </Section>
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
              <Section title="Add-ons">
                <Panel>
                  {data.addOns.length ? (
                    <ul className="divide-y divide-border text-sm">
                      {data.addOns.map((addOn) => (
                        <li key={addOn.name} className="flex justify-between py-2">
                          <span>
                            {addOn.name} · +{addOn.days} days
                          </span>
                          <span className="font-medium"><MoneyAmount amount={addOn.price} currency={"USD"} maximumFractionDigits={0} /></span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-sm text-muted-foreground">No add-ons yet.</p>
                  )}
                </Panel>
              </Section>
              <Section title="FAQ">
                <Panel className="space-y-3">
                  {data.faq.map((item) => (
                    <div key={item.q}>
                      <p className="text-sm font-medium">{item.q}</p>
                      <p className="text-sm text-muted-foreground">{item.a}</p>
                    </div>
                  ))}
                </Panel>
              </Section>
            </div>

            <Section title="Portfolio shown with this service">
              <Panel>
                <Bullets items={data.portfolio} />
              </Panel>
            </Section>
          </div>
        )}
      </AsyncState>
    </FreelancerShell>
  );
}
