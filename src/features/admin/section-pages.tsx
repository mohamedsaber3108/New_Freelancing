import { useQuery } from "@tanstack/react-query";

import { AsyncState, EmptyState, InlineLoading } from "@/components/states/state-views";
import { useSession } from "@/hooks/use-session";
import { useAdminT } from "@/i18n/admin";
import { useI18n } from "@/i18n/provider";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import { staffService } from "@/services/staff";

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

/** Overview: one real staff API count. No sample numbers: demo mode shows an empty frame instead. */
export function AdminOverview() {
  const t = useAdminT();
  const { formatNumber } = useI18n();
  const { user } = useSession();
  const counted = visibleSections(user?.permissions).find((s) => s.api);

  const query = useQuery({
    queryKey: ["admin", "overview-count", counted?.id],
    queryFn: () => staffService.count(counted!.api!),
    enabled: Boolean(counted) && !IS_MOCK_TRANSPORT,
  });

  let body;
  if (!counted) {
    body = (
      <EmptyState title={t("admin.overview.none.title")} body={t("admin.overview.none.body")} />
    );
  } else if (IS_MOCK_TRANSPORT) {
    body = (
      <EmptyState title={t("admin.overview.demo.title")} body={t("admin.overview.demo.body")} />
    );
  } else {
    body = (
      <AsyncState query={query} skeleton={<InlineLoading />}>
        {(count) => (
          <div
            className="max-w-xs rounded-xl border border-border bg-card p-5"
            data-testid="admin-count"
          >
            <p className="text-sm text-muted-foreground">
              {t(counted.labelKey)} · {t("admin.overview.count")}
            </p>
            <p className="mt-1 text-3xl font-semibold tabular-nums">{formatNumber(count)}</p>
          </div>
        )}
      </AsyncState>
    );
  }

  return (
    <>
      <PageTitle>{t("admin.overview.title")}</PageTitle>
      <p className="text-sm text-muted-foreground">{t("admin.overview.lead")}</p>
      {body}
    </>
  );
}
