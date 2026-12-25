import {
  AlertTriangle,
  CloudOff,
  Inbox,
  Loader2,
  Lock,
  RefreshCw,
  SearchX,
  TriangleAlert,
} from "lucide-react";
import { useSyncExternalStore, type ReactNode } from "react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";
import type { ApiError } from "@/types";
import { useTr } from "@/i18n/provider";

type StateShellProps = {
  icon: ReactNode;
  title: string;
  body: string;
  action?: ReactNode;
  tone?: "neutral" | "warning" | "error";
  className?: string;
};

function StateShell({ icon, title, body, action, tone = "neutral", className }: StateShellProps) {
  const tr = useTr();
  return (
    <div
      role="status"
      className={cn(
        "flex flex-col items-center justify-center gap-3 rounded-xl border border-dashed border-border bg-surface/60 px-6 py-10 text-center",
        className,
      )}
    >
      <span
        className={cn(
          "flex size-11 items-center justify-center rounded-full",
          tone === "neutral" && "bg-muted text-muted-foreground",
          tone === "warning" && "bg-warning/15 text-warning",
          tone === "error" && "bg-error/12 text-error",
        )}
      >
        {icon}
      </span>
      <div className="space-y-1">
        <p className="text-sm font-semibold text-foreground">{tr(title)}</p>
        <p className="mx-auto max-w-sm text-sm text-muted-foreground">{tr(body)}</p>
      </div>
      {action}
    </div>
  );
}

export function EmptyState({
  title,
  body,
  action,
}: {
  title?: string;
  body?: string;
  action?: ReactNode;
}) {
  const { tr, t } = useI18n();
  return (
    <StateShell
      icon={<Inbox className="size-5" aria-hidden />}
      title={tr(title) ?? t("state.empty.title")}
      body={tr(body) ?? t("state.empty.body")}
      action={action}
    />
  );
}

export function ErrorState({
  onRetry,
  message,
  reference,
}: {
  onRetry?: (() => void) | undefined;
  message?: string | undefined;
  reference?: string | undefined;
}) {
  const { t } = useI18n();
  return (
    <StateShell
      tone="error"
      icon={<AlertTriangle className="size-5" aria-hidden />}
      title={t("state.error.title")}
      body={message ?? t("state.error.body")}
      action={
        <>
          {onRetry ? (
            <Button variant="outline" size="sm" onClick={onRetry}>
              <RefreshCw className="size-4" aria-hidden />
              {t("common.retry")}
            </Button>
          ) : null}
          {reference ? (
            <details className="text-xs text-muted-foreground">
              <summary className="cursor-pointer">{t("state.error.details")}</summary>
              <bdi dir="ltr" className="break-all">
                {reference}
              </bdi>
            </details>
          ) : null}
        </>
      }
    />
  );
}

export function ForbiddenState() {
  const { t } = useI18n();
  return (
    <StateShell
      tone="warning"
      icon={<Lock className="size-5" aria-hidden />}
      title={t("state.forbidden.title")}
      body={t("state.forbidden.body")}
    />
  );
}

export function NotFoundState() {
  const { t } = useI18n();
  return (
    <StateShell
      icon={<SearchX className="size-5" aria-hidden />}
      title={t("state.notfound.title")}
      body={t("state.notfound.body")}
    />
  );
}

export function OfflineState({ onRetry }: { onRetry?: () => void }) {
  const { t } = useI18n();
  return (
    <StateShell
      tone="warning"
      icon={<CloudOff className="size-5" aria-hidden />}
      title={t("state.offline.title")}
      body={t("state.offline.body")}
      action={
        onRetry ? (
          <Button variant="outline" size="sm" onClick={onRetry}>
            {t("common.retry")}
          </Button>
        ) : null
      }
    />
  );
}

/** True while the browser reports a connection. Always true during server rendering. */
export function useOnline(): boolean {
  return useSyncExternalStore(
    (notify) => {
      window.addEventListener("online", notify);
      window.addEventListener("offline", notify);
      return () => {
        window.removeEventListener("online", notify);
        window.removeEventListener("offline", notify);
      };
    },
    () => navigator.onLine,
    () => true,
  );
}

/** Thin bar shown on every page while the browser is offline. Renders nothing when online. */
export function OfflineBanner() {
  const { t } = useI18n();
  const online = useOnline();
  if (online) return null;
  return (
    <div
      role="status"
      data-testid="offline-banner"
      className="flex items-center justify-center gap-2 border-b border-warning/30 bg-warning/10 px-4 py-2 text-sm text-foreground"
    >
      <CloudOff className="size-4 shrink-0 text-warning" aria-hidden />
      {t("state.offline.banner")}
    </div>
  );
}

export function PartialDataBanner({ onRetry }: { onRetry?: () => void }) {
  const { t } = useI18n();
  return (
    <div className="flex items-center gap-3 rounded-lg border border-warning/30 bg-warning/10 px-4 py-3 text-sm">
      <TriangleAlert className="size-4 shrink-0 text-warning" aria-hidden />
      <div className="flex-1">
        <p className="font-medium text-foreground">{t("state.partial.title")}</p>
        <p className="text-muted-foreground">{t("state.partial.body")}</p>
      </div>
      {onRetry ? (
        <Button size="sm" variant="ghost" onClick={onRetry}>
          {t("common.retry")}
        </Button>
      ) : null}
    </div>
  );
}

export function CardSkeleton({ rows = 3 }: { rows?: number }) {
  return (
    <Card className="space-y-3 border-border p-5 shadow-none">
      <div className="flex items-center gap-3">
        <Skeleton className="size-10 rounded-full" />
        <div className="flex-1 space-y-2">
          <Skeleton className="h-3.5 w-1/3" />
          <Skeleton className="h-3 w-1/2" />
        </div>
      </div>
      {Array.from({ length: rows }).map((_, i) => (
        <Skeleton key={i} className="h-3 w-full" />
      ))}
    </Card>
  );
}

export function GridSkeleton({ count = 3 }: { count?: number }) {
  return (
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
      {Array.from({ length: count }).map((_, i) => (
        <CardSkeleton key={i} />
      ))}
    </div>
  );
}

/** Whole-page loading placeholder: a heading block, a row of stat cards and a content card. */
export function PageSkeleton({ cards = 3 }: { cards?: number }) {
  const { t } = useI18n();
  return (
    <div role="status" aria-busy="true" aria-label={t("common.loading")} className="space-y-6">
      <div className="space-y-2">
        <Skeleton className="h-7 w-1/3" />
        <Skeleton className="h-4 w-1/2" />
      </div>
      <GridSkeleton count={cards} />
      <CardSkeleton rows={5} />
    </div>
  );
}

export function InlineLoading({ label }: { label?: string }) {
  const { tr, t } = useI18n();
  return (
    <p className="flex items-center gap-2 text-sm text-muted-foreground">
      <Loader2 className="size-4 animate-spin" aria-hidden />
      {tr(label) ?? t("common.loading")}
    </p>
  );
}

type AsyncStateProps<T> = {
  query: {
    isPending: boolean;
    isError: boolean;
    error: unknown;
    data: T | undefined;
    refetch: () => void;
  };
  skeleton?: ReactNode;
  isEmpty?: (data: T) => boolean;
  empty?: ReactNode;
  children: (data: T) => ReactNode;
};

/**
 * Single place where loading / error / empty / permission / not-found /
 * offline states are resolved, so every screen behaves identically.
 */
export function AsyncState<T>({ query, skeleton, isEmpty, empty, children }: AsyncStateProps<T>) {
  if (query.isPending) return <>{skeleton ?? <GridSkeleton />}</>;

  if (query.isError) {
    const err = query.error as ApiError | undefined;
    if (err?.code === "forbidden") return <ForbiddenState />;
    if (err?.code === "not_found") return <NotFoundState />;
    if (err?.code === "offline") return <OfflineState onRetry={query.refetch} />;
    return <ErrorState onRetry={query.refetch} message={err?.message} reference={err?.requestId} />;
  }

  if (!query.data) return <>{empty ?? <EmptyState />}</>;
  if (isEmpty?.(query.data)) return <>{empty ?? <EmptyState />}</>;

  return <>{children(query.data)}</>;
}
