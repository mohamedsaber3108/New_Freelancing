import { createFileRoute } from "@tanstack/react-router";

import { PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { Card } from "@/components/ui/card";
import { statusServices } from "@/features/marketing/content";
import { PublicShell } from "@/layouts/public-shell";
import { AsyncState, CardSkeleton, EmptyState } from "@/components/states/state-views";
import { useSystemStatus } from "@/hooks/use-platform";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/status")({
  head: () =>
    meta(
      "Platform status — live service health",
      "Current availability of the web application, AI discovery, payments, notifications, documents and reporting.",
    ),
  component: StatusPage,
});

const tone = {
  operational: "bg-success",
  degraded: "bg-warning",
  down: "bg-destructive",
} as const;

function StatusPage() {
  const degraded = statusServices.some((service) => service.state !== "operational");
  return (
    <PublicShell>
      <PageHero
        eyebrow="Status"
        title={degraded ? "Partially degraded service" : "All systems operational"}
        body="Live health of every part of the platform, updated continuously."
      />
      <Section>
        <SectionIntro title="Services" />
        <ul className="mt-8 divide-y divide-border/70 overflow-hidden rounded-lg border border-border">
          {statusServices.map((service) => (
            <li key={service.name} className="flex items-center justify-between bg-card px-5 py-4">
              <span className="text-sm font-medium">{service.name}</span>
              <span className="flex items-center gap-2 text-sm capitalize text-muted-foreground">
                <span className={cn("size-2 rounded-full", tone[service.state])} aria-hidden />
                {service.state}
              </span>
            </li>
          ))}
        </ul>
        <p className="mt-6 text-sm text-muted-foreground">
          Notifications are delivering with a short delay while we complete a queue migration. No
          messages are being lost.
        </p>
      </Section>
      <Section>
        <SectionIntro title="Incidents & maintenance" />
        <div className="mt-8">
          <IncidentFeed />
        </div>
      </Section>
    </PublicShell>
  );
}

function IncidentFeed() {
  const status = useSystemStatus();
  return (
    <AsyncState query={status} skeleton={<CardSkeleton rows={3} />}>
      {(data) => (
        <div className="space-y-6">
          {data.incidents.length ? (
            <ul className="space-y-4">
              {data.incidents.map((incident) => (
                <li key={incident.id} className="rounded-lg border border-border bg-card p-5">
                  <p className="font-medium">{incident.title}</p>
                  <p className="text-xs text-muted-foreground">
                    Started {incident.startedAt} · {incident.impact} · {incident.state}
                  </p>
                  <ul className="mt-3 space-y-1 border-s border-border ps-4 text-sm text-muted-foreground">
                    {incident.updates.map((update) => (
                      <li key={update.at}>
                        <span className="font-medium text-foreground">{update.at}</span> — {update.body}
                      </li>
                    ))}
                  </ul>
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState title="No open incidents" body="Everything has been running normally." />
          )}
          <div className="grid gap-4 md:grid-cols-2">
            {data.maintenance.map((item) => (
              <Card key={item.id} className="rounded-lg border-border p-5 shadow-none">
                <p className="font-medium">{item.title}</p>
                <p className="text-sm text-muted-foreground">{item.window}</p>
                <p className="text-xs text-muted-foreground">{item.impact}</p>
              </Card>
            ))}
          </div>
        </div>
      )}
    </AsyncState>
  );
}
