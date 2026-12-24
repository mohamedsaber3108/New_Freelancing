/**
 * /features — the central, public Features catalogue.
 *
 * Groups every real platform capability by the user's goal (Discover, Hire & buy, Deliver,
 * Sell & grow, For organizations, Money & trust). Each card links to a public overview and a
 * direct action (gated features route through login with a safe return-URL).
 *
 * This is the primary surface the USAM Master Ecosystem can link to for "explore everything
 * this platform does", and it is driven by the same registry as the Master catalogue files.
 */
import { createFileRoute } from "@tanstack/react-router";

import { FeatureCard } from "@/components/catalog/feature-card";
import { Breadcrumbs } from "@/components/marketing/breadcrumbs";
import { Container, PageHero, Section, meta } from "@/components/marketing/page-kit";
import {
  FEATURE_CATEGORIES,
  featuresByCategory,
} from "@/features/catalog/feature-registry";
import { useI18n } from "@/i18n/provider";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/features")({
  head: () =>
    meta(
      "Features — everything USAM Freelancing can do",
      "Explore every capability by goal: discover work, hire talent, deliver to a verified outcome, sell and grow, run an organization, and stay protected.",
      { path: "/features" },
    ),
  component: FeaturesPage,
});

function FeaturesPage() {
  const { tr, locale } = useI18n();

  return (
    <PublicShell>
      <PageHero
        eyebrow={tr("Platform features")}
        title={tr("Everything USAM Freelancing can do")}
        body={tr(
          "Grouped by what you're trying to achieve. Open any feature directly — or learn how it works first.",
        )}
      >
        <div className="mt-6">
          <Breadcrumbs
            items={[
              { label: tr("Home"), href: "/" },
              { label: tr("Features") },
            ]}
          />
        </div>
      </PageHero>

      {FEATURE_CATEGORIES.map((category, index) => {
        const items = featuresByCategory(category.id);
        if (items.length === 0) return null;
        const CategoryIcon = category.icon;
        return (
          <Section key={category.id} muted={index % 2 === 1}>
            <div className="flex items-start gap-3">
              <span className="grid size-11 shrink-0 place-items-center rounded-xl border border-border bg-surface text-primary">
                <CategoryIcon className="size-5" aria-hidden />
              </span>
              <div>
                <h2 className="text-2xl font-semibold tracking-[-0.02em]">
                  {locale === "ar" ? category.labelAr : tr(category.label)}
                </h2>
                <p className="mt-1 max-w-2xl text-sm text-muted-foreground">
                  {locale === "ar" ? category.descriptionAr : tr(category.description)}
                </p>
              </div>
            </div>
            <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {items.map((feature) => (
                <FeatureCard key={feature.id} feature={feature} />
              ))}
            </div>
          </Section>
        );
      })}

      <Section>
        <Container className="rounded-lg border border-border bg-card p-8 text-center">
          <h2 className="text-2xl font-semibold tracking-[-0.02em]">
            {tr("Not sure where to start?")}
          </h2>
          <p className="mx-auto mt-3 max-w-xl text-sm text-muted-foreground">
            {tr(
              "Describe your goal in one sentence and let Dalel route it to the right way to get it done.",
            )}
          </p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <a
              href="/dalel"
              className="focus-ring inline-flex h-10 items-center justify-center rounded-md bg-primary px-6 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
            >
              {tr("Ask Dalel")}
            </a>
            <a
              href="/explore"
              className="focus-ring inline-flex h-10 items-center justify-center rounded-md border border-input bg-background px-6 text-sm font-medium transition-colors hover:bg-accent"
            >
              {tr("Explore the platform")}
            </a>
          </div>
        </Container>
      </Section>
    </PublicShell>
  );
}
