import { Link } from "@tanstack/react-router";
import { AnimatePresence, motion } from "motion/react";
import { ChevronDown, Menu, Search, Sparkles } from "lucide-react";
import { useEffect, useState } from "react";

import { LocaleToggle, ThemeToggle } from "@/components/navigation/controls";
import { Button } from "@/components/ui/button";
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import { Sheet, SheetContent, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { megaMenus, primaryNav } from "@/features/marketing/content";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";

export function BrandMark({ className }: { className?: string }) {
  const { t } = useI18n();
  return (
    <Link
      to="/"
      className={cn(
        "inline-flex items-center gap-2 font-semibold tracking-[-0.02em] focus-ring rounded-md",
        className,
      )}
    >
      <span className="grid size-8 place-items-center rounded-lg bg-gradient-brand text-primary-foreground">
        <Sparkles className="size-4" aria-hidden />
      </span>
      {t("brand.name")}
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

export function MarketingNavbar() {
  const { t } = useI18n();
  const scrolled = useScrolled();
  const [open, setOpen] = useState<string | null>(null);

  return (
    <header
      onMouseLeave={() => setOpen(null)}
      className={cn(
        "sticky top-0 z-50 border-b transition-all duration-300",
        scrolled
          ? "border-border/70 bg-background/75 shadow-sm backdrop-blur-xl"
          : "border-transparent bg-background",
      )}
    >
      <div
        className={cn(
          "mx-auto flex w-full max-w-7xl items-center justify-between gap-4 px-4 transition-all duration-300 sm:px-6",
          scrolled ? "h-14" : "h-18",
        )}
      >
        <div className="flex items-center gap-7">
          <BrandMark />
          <nav aria-label="Primary" className="hidden items-center gap-1 lg:flex">
            {megaMenus.map((menu) => (
              <button
                key={menu.id}
                type="button"
                aria-expanded={open === menu.id}
                onMouseEnter={() => setOpen(menu.id)}
                onFocus={() => setOpen(menu.id)}
                onClick={() => setOpen(open === menu.id ? null : menu.id)}
                className={cn(
                  "focus-ring inline-flex items-center gap-1 rounded-md px-3 py-2 text-sm transition-colors",
                  open === menu.id ? "text-foreground" : "text-muted-foreground hover:text-foreground",
                )}
              >
                {menu.label}
                <ChevronDown
                  className={cn(
                    "size-3.5 transition-transform duration-200",
                    open === menu.id && "rotate-180",
                  )}
                  aria-hidden
                />
              </button>
            ))}
            {primaryNav.map((item) => (
              <Link
                key={item.to}
                to={item.to}
                onMouseEnter={() => setOpen(null)}
                className="focus-ring rounded-md px-3 py-2 text-sm text-muted-foreground transition-colors hover:text-foreground"
                activeProps={{ className: "text-foreground" }}
              >
                {item.label}
              </Link>
            ))}
          </nav>
        </div>

        <div className="flex items-center gap-2">
          <div className="hidden items-center gap-1 md:flex">
            <LocaleToggle />
            <ThemeToggle />
          </div>
          <Button asChild variant="ghost" size="sm" className="hidden sm:inline-flex">
            <Link to="/workspace">{t("nav.signin")}</Link>
          </Button>
          <Button asChild size="sm" className="hidden sm:inline-flex">
            <Link to="/explore">{t("nav.start")}</Link>
          </Button>
          <MobileMenu />
        </div>
      </div>

      <AnimatePresence>
        {open ? (
          <motion.div
            key={open}
            initial={{ opacity: 0, y: -8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            transition={{ duration: 0.18, ease: [0.22, 1, 0.36, 1] }}
            className="absolute inset-x-0 top-full hidden border-b border-border/70 bg-background/95 backdrop-blur-xl lg:block"
          >
            <div className="mx-auto grid w-full max-w-7xl gap-8 px-6 py-8 lg:grid-cols-[1fr_1fr_0.9fr]">
              {megaMenus
                .filter((m) => m.id === open)
                .map((menu) => (
                  <MegaContent key={menu.id} menuId={menu.id} onNavigate={() => setOpen(null)} />
                ))}
            </div>
          </motion.div>
        ) : null}
      </AnimatePresence>
    </header>
  );
}

function MegaContent({ menuId, onNavigate }: { menuId: string; onNavigate: () => void }) {
  const menu = megaMenus.find((m) => m.id === menuId);
  if (!menu) return null;
  return (
    <>
      {menu.columns.map((column) => (
        <div key={column.heading}>
          <p className="mb-3 text-xs font-medium uppercase tracking-[0.14em] text-muted-foreground">
            {column.heading}
          </p>
          <ul className="space-y-1">
            {column.links.map((link) => (
              <li key={link.label}>
                <Link
                  to={link.to}
                  onClick={onNavigate}
                  className="focus-ring group flex gap-3 rounded-lg p-2.5 transition-colors hover:bg-accent"
                >
                  <span className="mt-0.5 grid size-8 shrink-0 place-items-center rounded-md border border-border/70 bg-card text-foreground/80 transition-colors group-hover:border-primary/40 group-hover:text-primary">
                    <link.icon className="size-4" aria-hidden />
                  </span>
                  <span>
                    <span className="block text-sm font-medium">{link.label}</span>
                    <span className="block text-xs text-muted-foreground">{link.description}</span>
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      ))}
      {menu.feature ? (
        <div className="rounded-2xl border border-border/70 bg-surface-raised p-5">
          <p className="text-sm font-semibold">{menu.feature.title}</p>
          <p className="mt-2 text-sm text-muted-foreground">{menu.feature.body}</p>
          <Button asChild size="sm" className="mt-4">
            <Link to={menu.feature.to} onClick={onNavigate}>
              {menu.feature.cta}
            </Link>
          </Button>
        </div>
      ) : null}
    </>
  );
}

function MobileMenu() {
  const { t } = useI18n();
  const [open, setOpen] = useState(false);
  const close = () => setOpen(false);

  return (
    <Sheet open={open} onOpenChange={setOpen}>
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
      <SheetContent side="right" className="w-[20rem] overflow-y-auto p-6">
        <SheetTitle className="mb-4">{t("brand.name")}</SheetTitle>
        <Button asChild variant="outline" className="mb-4 w-full justify-start gap-2">
          <Link to="/explore" onClick={close}>
            <Search className="size-4" aria-hidden />
            Search the platform
          </Link>
        </Button>
        <Accordion type="single" collapsible className="w-full">
          {megaMenus.map((menu) => (
            <AccordionItem key={menu.id} value={menu.id}>
              <AccordionTrigger className="text-sm">{menu.label}</AccordionTrigger>
              <AccordionContent>
                <ul className="space-y-2">
                  {menu.columns.flatMap((c) => c.links).map((link) => (
                    <li key={link.label}>
                      <Link
                        to={link.to}
                        onClick={close}
                        className="flex items-center gap-2 py-1 text-sm text-muted-foreground"
                      >
                        <link.icon className="size-4" aria-hidden />
                        {link.label}
                      </Link>
                    </li>
                  ))}
                </ul>
              </AccordionContent>
            </AccordionItem>
          ))}
        </Accordion>
        <nav aria-label="Mobile" className="mt-4 flex flex-col gap-3">
          {primaryNav.map((item) => (
            <Link key={item.to} to={item.to} onClick={close} className="text-sm">
              {item.label}
            </Link>
          ))}
        </nav>
        <div className="mt-6 grid gap-2">
          <Button asChild variant="outline">
            <Link to="/workspace" onClick={close}>
              {t("nav.signin")}
            </Link>
          </Button>
          <Button asChild>
            <Link to="/explore" onClick={close}>
              {t("nav.start")}
            </Link>
          </Button>
        </div>
        <div className="mt-6 flex items-center gap-2">
          <LocaleToggle />
          <ThemeToggle />
        </div>
      </SheetContent>
    </Sheet>
  );
}
