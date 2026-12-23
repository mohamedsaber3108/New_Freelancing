import { createFileRoute, Link } from "@tanstack/react-router";

import { Section, meta } from "@/components/marketing/page-kit";
import { LandingFaqs, LandingPriceStats } from "@/components/seo/landing-extras";
import { loadLanding } from "@/components/seo/seo-api";
import { EmptyState } from "@/components/states/state-views";
import { Rating } from "@/design-system/primitives";
import { useI18n } from "@/i18n/provider";
import { PublicShell } from "@/layouts/public-shell";

/**
 * Programmatic landing page: providers who list one skill and work from one city.
 * The API decides whether the page may be indexed (apps/growth/seo.py::landing_decision): below
 * the minimum number of visible providers the page carries `noindex` and stays out of the sitemap.
 * Only real provider fields are shown, plus price statistics (only rows with enough accepted
 * proposals) and published help-centre FAQs, each from the API.
 */
export const Route = createFileRoute("/hire/$skill/$city")({
  loader: ({ params }) => loadLanding(params.skill, params.city),
  staleTime: 5 * 60_000,
  head: ({ loaderData, params }) => {
    const path = `/hire/${params.skill}/${params.city}`;
    if (!loaderData || !loaderData.indexable) {
      return meta("Providers by skill and city", "Providers listed by skill and city.", {
        noindex: true,
      });
    }
    const { skill, city } = loaderData;
    return meta(
      `${skill.name} providers in ${city.name}`,
      `${loaderData.providerCount} providers who list ${skill.name} and work from ${city.name}.`,
      { path },
    );
  },
  component: HirePage,
});

function HirePage() {
  const data = Route.useLoaderData();
  const params = Route.useParams();
  const { tr } = useI18n();
  const providers = data?.providers ?? [];

  return (
    <PublicShell>
      <Section>
        <div className="space-y-2">
          <h1 className="text-3xl font-semibold tracking-[-0.03em] sm:text-4xl">
            <bdi>{data?.skill.name || params.skill}</bdi>
            {" · "}
            <bdi>{data?.city.name || params.city}</bdi>
          </h1>
          <p className="max-w-2xl text-muted-foreground">
            {tr("Providers who list this skill and work from this city.")}
          </p>
        </div>
      </Section>
      <Section className="pt-0">
        {providers.length === 0 ? (
          <EmptyState
            title={tr("No providers listed yet")}
            body={tr("No public providers match this skill and city yet.")}
          />
        ) : (
          <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {providers.map((p) => (
              <li key={p.slug} className="rounded-lg border bg-card p-4">
                <h2 className="font-semibold">
                  <bdi>{p.name}</bdi>
                </h2>
                {p.headline ? (
                  <p className="mt-1 text-sm text-muted-foreground">
                    <bdi>{p.headline}</bdi>
                  </p>
                ) : null}
                <div className="mt-3 flex items-center justify-between gap-2">
                  {p.reviewCount > 0 ? (
                    <Rating value={p.rating} count={p.reviewCount} />
                  ) : (
                    <span className="text-xs text-muted-foreground">
                      {tr("No reviews yet")}
                    </span>
                  )}
                  <Link
                    to="/talent/$username"
                    params={{ username: p.slug }}
                    className="text-sm font-medium text-primary underline-offset-4 hover:underline"
                  >
                    {tr("View profile")}
                  </Link>
                </div>
              </li>
            ))}
          </ul>
        )}
      </Section>
      {providers.length > 0 ? (
        <Section className="space-y-8 pt-0">
          <LandingPriceStats stats={data?.priceStats} city={data?.city.name || params.city} />
          <LandingFaqs faqs={data?.faqs} />
        </Section>
      ) : null}
    </PublicShell>
  );
}
