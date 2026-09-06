import { createFileRoute } from "@tanstack/react-router";

import { PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { statusServices } from "@/features/marketing/content";
import { PublicShell } from "@/layouts/public-shell";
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
        <ul className="mt-8 divide-y divide-border/70 overflow-hidden rounded-2xl border border-border/70">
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
    </PublicShell>
  );
}
