import { Link } from "@tanstack/react-router";
import { Menu, Search } from "lucide-react";
import { Suspense, lazy, useEffect, useState } from "react";

import { UsamLogo, type LogoTone } from "@/components/brand/usam-logo";
import { MegaMenu } from "@/components/marketing/mega-menu";
import { DalelQuickAssistant } from "@/components/dalel/quick-assistant";
import { LocaleToggle, ThemeToggle } from "@/components/navigation/toggles";
import { Button } from "@/components/ui/button";
import { useSession } from "@/hooks/use-session";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";
import { roleHome } from "@/navigation/role-home";
import { useTr } from "@/i18n/provider";

export function BrandMark({ className, tone = "auto" }: { className?: string; tone?: LogoTone }) {
  const { t } = useI18n();
  return (
    <Link
      to="/"
      className={cn("focus-ring inline-flex items-center rounded-md", className)}
    >
      <UsamLogo tone={tone} title={t("brand.name")} className="h-7" />
    </Link>
  );
}

// Loaded on demand (spec 14 task 7): a signed-out visitor never downloads the account menus, and
// the mobile drawer loads on the first tap of its button.
const NotificationCenter = lazy(() =>
  import("@/components/navigation/controls").then((mod) => ({ default: mod.NotificationCenter })),
);
const UserMenu = lazy(() =>
  import("@/components/navigation/controls").then((mod) => ({ default: mod.UserMenu })),
);
const MobileMenu = lazy(() =>
  import("@/components/marketing/mobile-menu").then((mod) => ({ default: mod.MobileMenu })),
);

function useScrolled(threshold = 12) {
  const [scrolled, setScrolled] = useState(false);
  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > threshold);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, [threshold]);
  return scrolled;
}

/**
 * Public navigation. Discovery only when signed out; the signed-in state swaps
 * the marketing CTAs for the user's own workspace entry points.
 */
export function MarketingNavbar() {
  const { t, tr } = useI18n();
  const scrolled = useScrolled();
  const { isAuthenticated, user } = useSession();

  return (
    <header
      className={cn(
        "sticky top-0 z-50 border-b transition-all duration-300",
        scrolled
          ? "border-border bg-background/80 shadow-xs2 backdrop-blur-xl"
          : "border-transparent bg-background",
      )}
    >
      <div
        className={cn(
          "mx-auto flex w-full max-w-7xl items-center justify-between gap-4 px-4 transition-all duration-300 sm:px-6",
          scrolled ? "h-14" : "h-16",
        )}
      >
        <div className="flex items-center gap-6">
          <BrandMark />
          <MegaMenu />
        </div>

        <div className="flex items-center gap-1.5">
          <Button
            asChild
            variant="ghost"
            size="icon"
            aria-label={tr("Search")}
            className="hidden sm:inline-flex"
          >
            <Link to="/search">
              <Search className="size-4" aria-hidden />
            </Link>
          </Button>
          <div className="hidden lg:block">
            <DalelQuickAssistant />
          </div>
          <div className="hidden md:flex md:items-center md:gap-1">
            <LocaleToggle />
            <ThemeToggle />
          </div>

          {isAuthenticated && user ? (
            <>
              <Suspense fallback={null}>
                <NotificationCenter />
              </Suspense>
              <Button asChild size="sm" className="hidden sm:inline-flex">
                <Link to={roleHome[user.role]}>{tr("Dashboard")}</Link>
              </Button>
              <Suspense fallback={null}>
                <UserMenu />
              </Suspense>
            </>
          ) : (
            <>
              <Button asChild variant="ghost" size="sm" className="hidden sm:inline-flex">
                <Link to="/login">{t("nav.signin")}</Link>
              </Button>
              <Button asChild size="sm" className="hidden sm:inline-flex">
                <Link to="/register">{t("nav.start")}</Link>
              </Button>
            </>
          )}
          <MobileMenuButton />
        </div>
      </div>
    </header>
  );
}

/** The drawer's button. The drawer itself loads on the first tap and opens at once. */
function MobileMenuButton() {
  const tr = useTr();
  const [requested, setRequested] = useState(false);
  const button = (
    <Button
      variant="ghost"
      size="icon"
      aria-label={tr("Open menu")}
      aria-haspopup="dialog"
      className="min-h-11 min-w-11 lg:hidden"
      onClick={() => setRequested(true)}
    >
      <Menu className="size-5" aria-hidden />
    </Button>
  );
  if (!requested) return button;
  return (
    <Suspense fallback={button}>
      <MobileMenu defaultOpen />
    </Suspense>
  );
}
