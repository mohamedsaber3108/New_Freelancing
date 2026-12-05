import { Link, Outlet, useLocation, useRouter } from "@tanstack/react-router";
import { Menu, Search } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { UsamLogo } from "@/components/brand/usam-logo";
import { LocaleToggle, ThemeToggle } from "@/components/navigation/controls";
import { EmptyState, InlineLoading } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { useSession } from "@/hooks/use-session";
import { useAdminT } from "@/i18n/admin";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import { usePreferencesStore } from "@/stores/preferences-store";

import { visibleSections } from "./sections";

/**
 * Environment name and build id come from build-time env. They are never invented: when unset the
 * bar says "unknown", so a missing value is visible instead of looking like a real one.
 */
function readEnvLabels() {
  const env = import.meta.env as Record<string, string | undefined>;
  return {
    name: env["VITE_APP_ENV"] || env["MODE"] || "",
    sha: (env["VITE_BUILD_SHA"] ?? "").slice(0, 7),
  };
}

export function AdminEnvBar() {
  const t = useAdminT();
  const { name, sha } = readEnvLabels();
  return (
    <div
      role="region"
      aria-label={t("admin.env.label")}
      data-testid="admin-env-bar"
      className="flex flex-wrap items-center gap-x-4 gap-y-1 border-b border-border bg-muted px-4 py-1.5 text-xs text-muted-foreground"
    >
      <span>
        {t("admin.env.label")}:{" "}
        <strong className="text-foreground">{name || t("admin.env.unknown")}</strong>
      </span>
      <span>
        {t("admin.env.build")}:{" "}
        <code className="text-foreground">{sha || t("admin.env.unknown")}</code>
      </span>
      {IS_MOCK_TRANSPORT ? (
        <Badge variant="secondary" title={t("admin.env.demo.hint")} data-testid="admin-demo-badge">
          {t("admin.env.demo")}
        </Badge>
      ) : null}
    </div>
  );
}

function AdminNav({ onNavigate }: { onNavigate?: () => void }) {
  const t = useAdminT();
  const { user } = useSession();
  const pathname = useLocation({ select: (l) => l.pathname });
  const sections = visibleSections(user?.permissions);

  return (
    <nav aria-label={t("admin.nav.label")} className="space-y-1 p-3">
      {sections.map((section) => {
        const active =
          section.to === "/admin" ? pathname === "/admin" : pathname.startsWith(section.to);
        return (
          <Link
            key={section.id}
            to={section.to}
            onClick={onNavigate}
            aria-current={active ? "page" : undefined}
            className={cn(
              "flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors",
              "duration-[var(--usam-motion-duration-hover,160ms)] motion-reduce:transition-none",
              "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring",
              active
                ? "bg-primary/10 font-medium text-primary"
                : "text-muted-foreground hover:bg-muted hover:text-foreground",
            )}
          >
            <section.icon className="size-4 shrink-0" aria-hidden />
            <span className="flex-1 text-start">{t(section.labelKey)}</span>
          </Link>
        );
      })}
    </nav>
  );
}

/** Replaces the console when the signed-in account is not staff. */
function AdminForbidden() {
  const t = useAdminT();
  return (
    <div
      className="mx-auto flex min-h-dvh max-w-md items-center px-4"
      data-testid="admin-forbidden"
    >
      <div className="w-full">
        <EmptyState
          title={t("admin.forbidden.title")}
          body={t("admin.forbidden.body")}
          action={
            <Button asChild variant="outline" size="sm">
              <Link to="/workspace">{t("admin.forbidden.home")}</Link>
            </Button>
          }
        />
      </div>
    </div>
  );
}

/** Admin layout: route guard, env bar, sidebar, palette trigger. Child routes render in the Outlet. */
export function AdminShell() {
  const t = useAdminT();
  const { locale, dir } = useI18n();
  const { status, isAuthenticated, user } = useSession();
  const router = useRouter();
  const setCommandOpen = usePreferencesStore((s) => s.setCommandOpen);
  const [mounted, setMounted] = useState(false);
  const pathname = useLocation({ select: (l) => l.pathname });

  const [menuOpen, setMenuOpen] = useState(false);
  const mainRef = useRef<HTMLElement>(null);
  const navigatedRef = useRef(false);
  const lastPath = useRef(pathname);

  // After a client-side navigation move focus to <main>, so screen readers announce the new page
  // and keyboard users do not stay on the old link. Skipped on first load.
  useEffect(() => {
    if (lastPath.current === pathname) return;
    lastPath.current = pathname;
    mainRef.current?.focus({ preventScroll: true });
  }, [pathname]);

  // Wait for the browser so the server render and first client render match.
  useEffect(() => setMounted(true), []);

  const signedOut = mounted && (status === "unauthenticated" || status === "expired");
  useEffect(() => {
    // replace: the guarded page must not sit in history, or Back would bounce straight back to login.
    // The path check stops a second run while the router is already leaving /admin.
    if (signedOut && pathname.startsWith("/admin")) {
      void router.navigate({
        href: `/login?redirect=${encodeURIComponent(pathname)}`,
        replace: true,
      });
    }
  }, [signedOut, router, pathname]);

  if (!mounted || status === "loading" || signedOut) {
    return (
      <div className="flex min-h-dvh items-center justify-center" lang={locale} dir={dir}>
        <InlineLoading label={t("admin.loading")} />
      </div>
    );
  }

  const allowed = isAuthenticated && visibleSections(user?.permissions).length > 0;
  if (!allowed) {
    return (
      <div lang={locale} dir={dir}>
        <AdminForbidden />
      </div>
    );
  }

  return (
    <div className="flex min-h-dvh flex-col bg-muted/30" lang={locale} dir={dir}>
      <a href="#admin-content" className="skip-link">
        {t("admin.skip")}
      </a>
      <AdminEnvBar />
      <div className="flex min-h-0 flex-1">
        <aside className="hidden w-60 shrink-0 border-e border-border bg-background lg:block">
          <div className="flex h-14 items-center border-b border-border px-5">
            <Link
              to="/"
              aria-label="USAM"
              className="focus-ring inline-flex items-center rounded-md"
            >
              <UsamLogo className="h-6" title="USAM" />
            </Link>
          </div>
          <AdminNav />
        </aside>
        <div className="flex min-w-0 flex-1 flex-col">
          <header className="sticky top-0 z-30 flex h-14 items-center gap-2 border-b border-border bg-background/90 px-3 backdrop-blur sm:px-6">
            <Sheet open={menuOpen} onOpenChange={setMenuOpen}>
              <SheetTrigger asChild>
                <Button
                  variant="ghost"
                  size="icon"
                  aria-label={t("admin.menu.open")}
                  className="min-h-11 min-w-11 lg:hidden"
                >
                  <Menu className="size-5" aria-hidden />
                </Button>
              </SheetTrigger>
              <SheetContent
                side={dir === "rtl" ? "right" : "left"}
                className="w-72 p-0"
                onCloseAutoFocus={(e) => {
                  if (!navigatedRef.current) return;
                  navigatedRef.current = false;
                  e.preventDefault();
                  mainRef.current?.focus({ preventScroll: true });
                }}
              >
                <SheetTitle className="px-5 py-4">{t("admin.title")}</SheetTitle>
                <AdminNav
                  onNavigate={() => {
                    navigatedRef.current = true;
                    setMenuOpen(false);
                  }}
                />
              </SheetContent>
            </Sheet>
            <span className="hidden text-sm font-semibold sm:inline">{t("admin.title")}</span>
            <div className="flex-1" />
            <Button
              variant="outline"
              size="sm"
              onClick={() => setCommandOpen(true)}
              aria-label={t("admin.search")}
              className="min-h-9 justify-between gap-4 text-muted-foreground sm:w-56"
            >
              <span className="inline-flex items-center gap-2">
                <Search className="size-4" aria-hidden />
                <span className="hidden sm:inline">{t("admin.search")}</span>
              </span>
              <kbd
                className="hidden rounded border border-border px-1.5 text-[10px] sm:inline"
                dir="ltr"
              >
                {t("admin.search.hint")}
              </kbd>
            </Button>
            <LocaleToggle />
            <ThemeToggle />
          </header>
          <main
            id="admin-content"
            tabIndex={-1}
            ref={mainRef}
            key={pathname}
            className="admin-page-in mx-auto w-full max-w-6xl flex-1 space-y-6 p-4 sm:p-6"
          >
            <Outlet />
          </main>
        </div>
      </div>
    </div>
  );
}
