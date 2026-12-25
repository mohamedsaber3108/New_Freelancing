import { createFileRoute, Link } from "@tanstack/react-router";

import { CTABanner, PageHero, Section, SectionIntro } from "@/components/marketing/page-kit";
import { listRoute } from "@/components/seo/catalog-head";
import { categories } from "@/features/marketing/content";
import { PublicShell } from "@/layouts/public-shell";
import { Reveal } from "@/components/motion/reveal";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/categories")({
  ...listRoute("categories"),
  component: CategoriesPage,
});

function CategoriesPage() {
  const tr = useTr();
  return (
    <PublicShell>
      <PageHero
        eyebrow={tr("Categories")}
        title={tr("Every discipline, one delivery standard.")}
        body={tr("Category is only a starting point. Whatever you browse, the scope, funding, QA and verification work the same way.")}
        primary={{ label: tr("Start with a problem instead"), to: "/explore" }}
      />
      <Section>
        <SectionIntro title={tr("Browse by discipline")} />
        <Reveal as="ul" className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {categories.map((category) => (
            <li key={category.name}>
              <Link
                to="/talent"
                className="focus-ring block h-full rounded-lg border border-border bg-card p-6 transition-colors hover:border-primary/40"
              >
                <category.icon className="size-5 text-primary" aria-hidden />
                <h2 className="mt-4 text-sm font-semibold">{tr(category.name)}</h2>
                <p className="mt-1 text-sm text-muted-foreground">{category.count}{" "}{tr("providers")}</p>
              </Link>
            </li>
          ))}
        </Reveal>
      </Section>
      <CTABanner />
    </PublicShell>
  );
}
