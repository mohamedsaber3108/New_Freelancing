import { useQuery } from "@tanstack/react-query";

import { RevealGroup, RevealItem } from "@/components/motion/motion-kit";
import { AsyncState, EmptyState, InlineLoading } from "@/components/states/state-views";
import { useSession } from "@/hooks/use-session";
import { useAdminT } from "@/i18n/admin";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import { staffService, type StaffMetric, type StaffMetricKey } from "@/services/staff";

import { ADMIN_SECTIONS, visibleSections, type AdminSectionId } from "./sections";

function PageTitle({ children }: { children: string }) {
  return (
    <h1 className="text-balance text-xl font-semibold tracking-[-0.02em] sm:text-2xl">
      {children}
    </h1>
  );
}

/** Reserved page for a section whose data screens are built later (ADM-04 to ADM-06). */
export function AdminSectionPage({ id }: { id: AdminSectionId }) {
  const t = useAdminT();
  const { user } = useSession();
  const section = ADMIN_SECTIONS.find((s) => s.id === id)!;
  const allowed = visibleSections(user?.permissions).some((s) => s.id === id);

  return (
    <>
      <PageTitle>{t(section.labelKey)}</PageTitle>
      {allowed ? (
        <EmptyState title={t("admin.section.soon.title")} body={t("admin.section.soon.body")} />
      ) : (
        <div data-testid="admin-section-forbidden">
          <EmptyState title={t("admin.forbidden.title")} body={t("admin.section.forbidden")} />
        </div>
      )}
    </>
  );
}

const METRIC_KEYS: readonly StaffMetricKey[] = [
  "open_briefs",
  "active_contracts",
  "open_disputes",
  "verification_queue",
  "escrow_held",
];

/** One KPI card: number, its definition (always visible text) and when it was read. */
function MetricCard({ metric }: { metric: StaffMetric }) {
  const t = useAdminT();
  const { locale, formatNumber, formatDate } = useI18n();
  const key = metric.key;
  const amount = metric.value === null ? Number.NaN : Number(metric.value);
  // A missing or unreadable number is shown as "Not available", never as 0.
  // Money without a currency code is never shown as a number.
  const isMoney = key === "escrow_held";
  const known = metric.value !== null && Number.isFinite(amount) && (!isMoney || !!metric.unit);
  const noneHeld = !known && metric.reason === "none held";
  // Exact amount: the currency's own decimals (no rounding), the app locale, the currency code.
  const text = !known
    ? t(noneHeld ? "admin.overview.none_held" : "admin.overview.unavailable")
    : metric.unit
      ? new Intl.NumberFormat(locale === "ar" ? "ar-EG" : "en-US", {
          style: "currency",
          currency: metric.unit,
          currencyDisplay: "code",
        }).format(amount)
      : formatNumber(amount);

  return (
    <div
      className="h-full rounded-xl border border-border bg-card p-5"
      data-testid={`admin-metric-${key}`}
    >
      <p className="text-sm font-medium text-muted-foreground">{t(`admin.metric.${key}.title`)}</p>
      <p
        className={cn(
          "mt-1 font-semibold tabular-nums",
          known ? "text-3xl" : "text-xl text-muted-foreground",
        )}
        data-testid={`admin-metric-${key}-value`}
      >
        <bdi dir="auto">{text}</bdi>
      </p>
      {!known && !noneHeld && (
        <p className="mt-1 text-xs text-muted-foreground">{t("admin.overview.unavailable.hint")}</p>
      )}
      <p className="mt-3 text-xs text-muted-foreground">{t(`admin.metric.${key}.def`)}</p>
      <p className="mt-1 text-xs text-muted-foreground">
        {t("admin.overview.asof")} <bdi dir="auto">{formatDate(metric.as_of)}</bdi>
      </p>
    </div>
  );
}

/** Overview: live KPI cards from /staff/metrics/. No sample numbers: demo mode shows an empty frame. */
export function AdminOverview() {
  const t = useAdminT();

  const query = useQuery({
    queryKey: ["admin", "metrics"],
    queryFn: staffService.metrics,
    enabled: !IS_MOCK_TRANSPORT,
  });

  const body = IS_MOCK_TRANSPORT ? (
    <EmptyState title={t("admin.overview.demo.title")} body={t("admin.overview.demo.body")} />
  ) : (
    <AsyncState
      query={query}
      skeleton={<InlineLoading label={t("admin.overview.loading")} />}
      isEmpty={(metrics) => !metrics.some((m) => METRIC_KEYS.includes(m.key))}
      empty={
        <EmptyState title={t("admin.overview.empty.title")} body={t("admin.overview.empty.body")} />
      }
    >
      {(metrics) => (
        <RevealGroup className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {metrics
            .filter((m) => METRIC_KEYS.includes(m.key))
            .map((m) => (
              <RevealItem key={m.key}>
                <MetricCard metric={m} />
              </RevealItem>
            ))}
        </RevealGroup>
      )}
    </AsyncState>
  );

  return (
    <>
      <PageTitle>{t("admin.overview.title")}</PageTitle>
      <p className="text-sm text-muted-foreground">{t("admin.overview.lead")}</p>
      {body}
    </>
  );
}
