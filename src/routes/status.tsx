import { createFileRoute } from "@tanstack/react-router";

import { Container, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { AsyncState, CardSkeleton } from "@/components/states/state-views";
import { Card } from "@/components/ui/card";
import { useSystemStatus } from "@/hooks/use-platform";
import { useI18n } from "@/i18n/provider";
import { PublicShell } from "@/layouts/public-shell";
import { cn } from "@/lib/utils";
import type { ServiceState, SystemStatus } from "@/types/platform";

export const Route = createFileRoute("/status")({
  head: () =>
    meta(
      "Platform status — measured service health",
      "The measured state of the database, background jobs, email and the payment provider.",
    ),
  component: StatusPage,
});

const STATE: Record<ServiceState, { dot: string; label: string }> = {
  operational: { dot: "bg-success", label: "Working" },
  degraded: { dot: "bg-warning", label: "Slower than normal" },
  down: { dot: "bg-destructive", label: "Not working" },
  unknown: { dot: "bg-muted-foreground/50", label: "Unknown" },
};

const HEADLINE: Record<ServiceState, string> = {
  operational: "All checked services are working",
  degraded: "Some services are slower than normal",
  down: "A main service is not working",
  unknown: "No known problems, some checks have no recent data",
};

function StatusPage() {
  const { tr } = useI18n();
  const status = useSystemStatus();
  return (
    <PublicShell>
      <PageHero
        eyebrow={tr("Status")}
        title={tr("Platform status")}
        body={tr("Every state here comes from a real check. When there is no recent data we say unknown.")}
      />
      <Section>
        <AsyncState query={status} skeleton={<CardSkeleton rows={4} />}>
          {(data) => <Measured data={data} />}
        </AsyncState>
      </Section>
    </PublicShell>
  );
}

function Measured({ data }: { data: SystemStatus }) {
  const { tr, locale } = useI18n();
  const time = (iso: string) =>
    new Intl.DateTimeFormat(locale === "ar" ? "ar-EG" : "en-US", {
      dateStyle: "medium",
      timeStyle: "short",
    }).format(new Date(iso));
  return (
    <>
      <SectionIntro title={tr(HEADLINE[data.overall])} body={`${tr("Last check")}: ${time(data.updatedAt)}`} />
      <ul className="mt-8 divide-y divide-border/70 overflow-hidden rounded-lg border border-border">
        {data.services.map((service) => (
          <li key={service.id} className="flex items-center justify-between gap-4 bg-card px-5 py-4">
            <span className="text-sm font-medium">{tr(service.name)}</span>
            <span className="flex items-center gap-2 text-sm text-muted-foreground">
              <span className={cn("size-2 rounded-full", STATE[service.state].dot)} aria-hidden />
              {tr(STATE[service.state].label)}
            </span>
          </li>
        ))}
      </ul>
      {/* Staff-written records only. With none, the block is not shown. */}
      {data.incidents.length || data.maintenance.length ? (
        <Container className="mt-12 px-0 sm:px-0">
          <SectionIntro title={tr("Incidents and maintenance")} />
          <ul className="mt-6 space-y-4">
            {data.incidents.map((incident) => (
              <li key={incident.id}>
                <Card className="rounded-lg border-border p-5 shadow-none">
                  <p className="font-medium">{tr(incident.title)}</p>
                  <p className="text-xs text-muted-foreground">
                    {time(incident.startedAt)} · {incident.impact}
                  </p>
                </Card>
              </li>
            ))}
            {data.maintenance.map((item) => (
              <li key={item.id}>
                <Card className="rounded-lg border-border p-5 shadow-none">
                  <p className="font-medium">{tr(item.title)}</p>
                  <p className="text-sm text-muted-foreground">{item.window}</p>
                  <p className="text-xs text-muted-foreground">{item.impact}</p>
                </Card>
              </li>
            ))}
          </ul>
        </Container>
      ) : null}
    </>
  );
}
