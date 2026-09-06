import { createFileRoute } from "@tanstack/react-router";

import { CatalogSection } from "@/components/marketing/catalog-section";
import { CTABanner, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { ServiceCard } from "@/components/marketplace/cards";
import { useServices } from "@/hooks/use-platform-data";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/services")({
  head: () => meta("Services — packaged, scoped and priced before you commit", "Browse packaged services with fixed scope, published pricing and clear delivery windows."),
  component: ServicesPage,
});

function ServicesPage() {
  const query = useServices();
  return (
    <PublicShell>
      <PageHero
        eyebrow="Packaged services"
        title="Work you can buy the way you buy a product."
        body="Every service has a fixed scope, a published price, a delivery window and acceptance criteria written before the contract starts."
        primary={{ label: "Describe your problem", to: "/explore" }}
        secondary={{ label: "How it works", to: "/how-it-works" }}
      />
      <Section>
        <SectionIntro title="Packaged services" body="Basic, standard and premium tiers with the same acceptance discipline." />
        <div className="mt-8">
          <CatalogSection query={query} keyOf={(item) => item.id} render={(item) => <ServiceCard service={item} />} />
        </div>
      </Section>
      <CTABanner />
    </PublicShell>
  );
}
