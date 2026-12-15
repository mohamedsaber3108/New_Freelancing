/**
 * Homepage numbers from real data (Spec 12 task 8). Reads GET /public/homepage-metrics. The server
 * leaves out any number below the minimum sample, and `visibleMetrics` checks that again. With no
 * number to show, or in demo mode, the block renders nothing: no placeholder, no invented count.
 */
import { useQuery } from "@tanstack/react-query";

import { helpFor } from "@/i18n/help";
import { useI18n } from "@/i18n/provider";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import { helpService } from "@/services/help";

import { visibleMetrics } from "./help-logic";

export function HomeMetrics() {
  const { locale, formatNumber, formatDate } = useI18n();
  const h = helpFor(locale);
  const query = useQuery({
    queryKey: ["public", "homepage-metrics"],
    queryFn: helpService.homepageMetrics,
    enabled: !IS_MOCK_TRANSPORT,
    staleTime: 5 * 60_000,
  });
  const rows = visibleMetrics(query.data);
  if (rows.length === 0) return null;
  return (
    <section
      aria-labelledby="home-metrics"
      className="mt-10 border-t border-border pt-6"
      data-testid="home-metrics"
    >
      <h3 id="home-metrics" className="text-sm font-semibold">
        {h.metricsTitle}
      </h3>
      <dl className="mt-3 grid gap-x-10 gap-y-4 sm:grid-cols-3">
        {rows.map((m) => (
          <div key={m.key}>
            <dt className="text-xs text-muted-foreground">{h[m.key]}</dt>
            <dd className="text-2xl font-semibold tracking-[-0.02em]">
              <bdi>{formatNumber(m.value)}</bdi>
            </dd>
            <p className="text-xs text-muted-foreground">
              {h.asOf} <bdi>{formatDate(m.asOf)}</bdi>
            </p>
          </div>
        ))}
      </dl>
      <p className="mt-3 text-xs text-muted-foreground">{h.metricsLead}</p>
    </section>
  );
}
