import { Link } from "@tanstack/react-router";
import { Menu, Search } from "lucide-react";
import { useEffect, useState } from "react";

import { UsamLogo, type LogoTone } from "@/components/brand/usam-logo";
import { MegaMenu, MegaMenuMobile } from "@/components/marketing/mega-menu";
import { DalelQuickAssistant } from "@/components/dalel/quick-assistant";
import {
  LocaleToggle,
  NotificationCenter,
  ThemeToggle,
  UserMenu,
} from "@/components/navigation/controls";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { useSession } from "@/hooks/use-session";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";
import { roleHome } from "@/navigation/nav-config";

export function BrandMark({
  className,
  tone = "auto",
}: {
  className?: string;
  tone?: LogoTone;
}) {
  const { t } = useI18n();
  return (
    <Link
      to="/"
      aria-label={t("brand.name")}
      className={cn("focus-ring inline-flex items-center rounded-md", className)}
    >
      <UsamLogo tone={tone} title={t("brand.name")} className="h-7" />
    </Link>
  );
}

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
          <Button asChild variant="ghost" size="icon" aria-label="Search" className="hidden sm:inline-flex">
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
              <NotificationCenter />
              <Button asChild size="sm" className="hidden sm:inline-flex">
                <Link to={roleHome[user.role]}>{tr("Dashboard")}</Link>
              </Button>
              <UserMenu />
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
          <MobileMenu />
        </div>
      </div>
    </header>
  );
}

function MobileMenu() {
  const { t, tr } = useI18n();
  const [open, setOpen] = useState(false);
  const { isAuthenticated, user } = useSession();
  const close = () => setOpen(false);

  return (
    <Sheet open={open} onOpenChange={setOpen}>
      <SheetTrigger asChild>
        <Button variant="ghost" size="icon" aria-label="Open menu" className="min-h-11 min-w-11 lg:hidden">
          <Menu className="size-5" aria-hidden />
        </Button>
      </SheetTrigger>
      <SheetContent side="right" className="flex w-[20rem] flex-col overflow-y-auto p-6">
        <SheetTitle className="mb-5">{t("brand.name")}</SheetTitle>

        <Button asChild className="mb-3 justify-start gap-2">
          <Link to="/dalel" onClick={close}>
            {tr("Ask Dalel")}
          </Link>
        </Button>
        <Button asChild variant="outline" className="mb-5 justify-start gap-2">
          <Link to="/search" onClick={close}>
            <Search className="size-4" aria-hidden />
            {tr("Search the platform")}
          </Link>
        </Button>

        <MegaMenuMobile onNavigate={close} />

        <div className="mt-6 grid gap-2">
          {isAuthenticated && user ? (
            <Button asChild>
              <Link to={roleHome[user.role]} onClick={close}>
                {tr("Go to dashboard")}
              </Link>
            </Button>
          ) : (
            <>
              <Button asChild variant="outline">
                <Link to="/login" onClick={close}>
                  {t("nav.signin")}
                </Link>
              </Button>
              <Button asChild>
                <Link to="/register" onClick={close}>
                  {t("nav.start")}
                </Link>
              </Button>
            </>
          )}
        </div>

        <div className="mt-6 flex items-center gap-2">
          <LocaleToggle />
          <ThemeToggle />
        </div>
      </SheetContent>
    </Sheet>
  );
}
