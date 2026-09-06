import { Link } from "@tanstack/react-router";
import { Menu, Sparkles } from "lucide-react";
import type { ReactNode } from "react";

import { LocaleToggle, ThemeToggle } from "@/components/navigation/controls";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { useI18n } from "@/i18n/provider";
import { publicNav } from "@/navigation/nav-config";

function BrandMark() {
  const { t } = useI18n();
  return (
    <Link to="/" className="inline-flex items-center gap-2 font-semibold tracking-[-0.02em]">
      <span className="grid size-8 place-items-center rounded-lg bg-gradient-brand text-primary-foreground">
        <Sparkles className="size-4" aria-hidden />
      </span>
      {t("brand.name")}
    </Link>
  );
}

/** Marketing / unauthenticated shell. */
export function PublicShell({ children }: { children: ReactNode }) {
  const { t } = useI18n();

  return (
    <div className="flex min-h-screen flex-col bg-background">
      <header className="sticky top-0 z-40 border-b border-border/70 bg-background/80 backdrop-blur-xl">
        <div className="mx-auto flex h-16 w-full max-w-7xl items-center justify-between gap-4 px-4 sm:px-6">
          <div className="flex items-center gap-8">
            <BrandMark />
            <nav aria-label="Primary" className="hidden items-center gap-6 lg:flex">
              {publicNav.map((item) => (
                <a
                  key={item.labelKey}
                  href={item.hash ?? "#"}
                  className="text-sm text-muted-foreground transition-colors hover:text-foreground"
                >
                  {t(item.labelKey)}
                </a>
              ))}
            </nav>
          </div>
          <div className="flex items-center gap-2">
            <div className="hidden items-center gap-2 sm:flex">
              <LocaleToggle />
              <ThemeToggle />
            </div>
            <Button asChild variant="ghost" size="sm" className="hidden sm:inline-flex">
              <Link to="/workspace">{t("nav.signin")}</Link>
            </Button>
            <Button asChild size="sm">
              <Link to="/workspace">{t("nav.start")}</Link>
            </Button>
            <Sheet>
              <SheetTrigger asChild>
                <Button
                  variant="ghost"
                  size="icon"
                  aria-label="Open menu"
                  className="min-h-11 min-w-11 lg:hidden"
                >
                  <Menu className="size-5" aria-hidden />
                </Button>
              </SheetTrigger>
              <SheetContent side="right" className="w-72 p-6">
                <SheetTitle className="mb-6">{t("brand.name")}</SheetTitle>
                <nav aria-label="Mobile" className="flex flex-col gap-4">
                  {publicNav.map((item) => (
                    <a key={item.labelKey} href={item.hash ?? "#"} className="text-sm">
                      {t(item.labelKey)}
                    </a>
                  ))}
                </nav>
                <div className="mt-6 flex items-center gap-2">
                  <LocaleToggle />
                  <ThemeToggle />
                </div>
              </SheetContent>
            </Sheet>
          </div>
        </div>
      </header>

      <main className="flex-1">{children}</main>

      <footer className="border-t border-border/70 py-10">
        <div className="mx-auto flex w-full max-w-7xl flex-wrap items-center justify-between gap-4 px-4 text-sm text-muted-foreground sm:px-6">
          <BrandMark />
          <p>{t("brand.tagline")}</p>
        </div>
      </footer>
    </div>
  );
}
