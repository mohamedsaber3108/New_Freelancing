import { createFileRoute, Link } from "@tanstack/react-router";

import { Section, meta } from "@/components/marketing/page-kit";
import { loadSector } from "@/components/seo/seo-api";
import { EmptyState } from "@/components/states/state-views";
import { useI18n } from "@/i18n/provider";
import { PublicShell } from "@/layouts/public-shell";

/**
 * Programmatic page: published services in one category whose providers work in one industry.
 * The API decides whether the page may be indexed (apps/growth/seo.py::sector_page): below the
 * minimum number of visible providers the page carries `noindex` and stays out of the sitemap.
 * Only real service fields are shown. No ratings, prices or statistics are made up.
 */
export const Route = createFileRoute("/services/for/$category/$industry")({
  loader: ({ params }) => loadSector(params.category, params.industry),
  staleTime: 5 * 60_000,
  head: ({ loaderData }) => {
    if (!loaderData || !loaderData.indexable) {
      return meta("Services by category and industry", "Services listed by category and industry.", {
        noindex: true,
      });
    }
    const { category, industry } = loaderData;
    return meta(
      `${category.name} services for ${industry.name}`,
      `${loaderData.services.length} published ${category.name} services from ${loaderData.providerCount} providers who work in ${industry.name}.`,
      { path: loaderData.path },
    );
  },
  component: SectorPage,
});

function SectorPage() {
  const data = Route.useLoaderData();
  const params = Route.useParams();
  const { tr } = useI18n();
  const services = data?.services ?? [];

  return (
    <PublicShell>
      <Section>
        <div className="space-y-2">
          <h1 className="text-3xl font-semibold tracking-[-0.03em] sm:text-4xl">
            <bdi>{data?.category.name || params.category}</bdi>
            {" · "}
            <bdi>{data?.industry.name || params.industry}</bdi>
          </h1>
          <p className="max-w-2xl text-muted-foreground">
            {tr("Published services in this category from providers who work in this industry.")}
          </p>
        </div>
      </Section>
      <Section className="pt-0">
        {services.length === 0 ? (
          <EmptyState
            title={tr("No services listed yet")}
            body={tr("No published services match this category and industry yet.")}
          />
        ) : (
          <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {services.map((s) => (
              <li key={s.slug} className="rounded-lg border bg-card p-4">
                <h2 className="font-semibold">
                  <bdi>{s.title}</bdi>
                </h2>
                {s.summary ? (
                  <p className="mt-1 text-sm text-muted-foreground">
                    <bdi>{s.summary}</bdi>
                  </p>
                ) : null}
                <div className="mt-3 flex items-center justify-between gap-2">
                  <span className="text-xs text-muted-foreground">
                    <bdi>{s.providerName}</bdi>
                  </span>
                  <Link
                    to="/services/$slug"
                    params={{ slug: s.slug }}
                    className="text-sm font-medium text-primary underline-offset-4 hover:underline"
                  >
                    {tr("View service")}
                  </Link>
                </div>
              </li>
            ))}
          </ul>
        )}
      </Section>
    </PublicShell>
  );
}
