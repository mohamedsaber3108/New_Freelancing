import { createFileRoute } from "@tanstack/react-router";

import { CatalogSection } from "@/components/marketing/catalog-section";
import { CTABanner, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { TeamCard } from "@/components/marketplace/cards";
import { useTeams } from "@/hooks/use-platform-data";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/teams")({
  head: () => meta("Teams — assembled squads with real capacity", "Browse assembled delivery squads with visible roles, capacity and delivery history."),
  component: TeamsPage,
});

function TeamsPage() {
  const query = useTeams();
  return (
    <PublicShell>
      <PageHero
        eyebrow="Available teams"
        title="A squad composed around one outcome."
        body="Roles, capacity and delivery history are visible before you engage. Teams stay accountable to the same milestones and QA gates as individuals."
        primary={{ label: "Describe your problem", to: "/explore" }}
        secondary={{ label: "How it works", to: "/how-it-works" }}
      />
      <Section>
        <SectionIntro title="Available teams" body="Composition and current capacity shown on every team." />
        <div className="mt-8">
          <CatalogSection query={query} keyOf={(item) => item.id} render={(item) => <TeamCard team={item} />} />
        </div>
      </Section>
      <CTABanner />
    </PublicShell>
  );
}
