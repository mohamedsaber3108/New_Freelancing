/**
 * FeatureCard — a consistent, accessible card for presenting a platform feature
 * (label, icon, short description, status, and a clear action).
 *
 * Used on the public Features/Explore hub and in related-feature sections. It renders a
 * public "Learn more" link (overview page) and, when relevant, a direct action link that
 * honors authentication via `appLinkFor` (so protected features route through login with a
 * safe return-URL).
 */
import { ArrowRight, Lock } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { appLinkFor, type FeatureEntry } from "@/features/catalog/feature-registry";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";

function StatusBadge({ status }: { status: FeatureEntry["status"] }) {
  const { tr } = useI18n();
  if (status === "live") return null; // live is the default; no badge noise
  const label =
    status === "beta" ? tr("Beta") : status === "planned" ? tr("Planned") : tr("Unavailable");
  return (
    <Badge
      variant="secondary"
      className="rounded-full px-2 py-0.5 text-[10px] uppercase tracking-wide"
    >
      {tr(label)}
    </Badge>
  );
}

export function FeatureCard({ feature, className }: { feature: FeatureEntry; className?: string }) {
  const { tr, locale } = useI18n();
  const name = locale === "ar" ? feature.nameAr : feature.name;
  const description = locale === "ar" ? feature.descriptionAr : feature.description;
  const Icon = feature.icon;
  const requiresAuth = feature.access !== "public";
  const actionHref = appLinkFor(feature);
  const isPlanned = feature.status === "planned" || feature.status === "unavailable";

  return (
    <div
      className={cn(
        "group flex h-full flex-col rounded-lg border border-border bg-card p-5 transition-colors hover:border-primary/40",
        className,
      )}
    >
      <div className="flex items-start justify-between gap-3">
        <span className="grid size-10 shrink-0 place-items-center rounded-xl border border-border bg-surface text-primary">
          <Icon className="size-5" aria-hidden />
        </span>
        <StatusBadge status={feature.status} />
      </div>

      <h3 className="mt-4 text-base font-semibold">{name}</h3>
      <p className="mt-2 flex-1 text-sm leading-relaxed text-muted-foreground">{tr(description)}</p>

      {feature.note ? (
        <p className="mt-3 text-xs leading-relaxed text-muted-foreground">{tr(feature.note)}</p>
      ) : null}

      <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
        {/* Public overview — always safe. Plain anchors are used because destinations are
            data-driven (registry) rather than statically-typed router routes. */}
        <a
          href={feature.overviewPath}
          className="focus-ring inline-flex items-center gap-1 rounded font-medium text-foreground underline-offset-4 hover:underline"
        >
          {tr("Learn more")}
          <ArrowRight className="size-3.5 rtl:rotate-180" aria-hidden />
        </a>

        {/* Direct action — hidden for planned/unavailable features (honest) */}
        {!isPlanned ? (
          <a
            href={actionHref}
            className="focus-ring inline-flex items-center gap-1 rounded font-medium text-primary underline-offset-4 hover:underline"
          >
            {requiresAuth ? (
              <>
                <Lock className="size-3.5" aria-hidden />
                {tr("Open")}
              </>
            ) : (
              tr("Open")
            )}
          </a>
        ) : (
          <span className="text-xs text-muted-foreground">{tr("Coming soon")}</span>
        )}
      </div>
    </div>
  );
}
