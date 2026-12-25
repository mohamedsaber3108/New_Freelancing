/**
 * Mobile navigation drawer, loaded when its button is first tapped (navbar.tsx), so the drawer,
 * the accordion and their dependencies are not part of the first page load (spec 14 task 7).
 */
import { Link } from "@tanstack/react-router";
import { Menu, Search } from "lucide-react";
import { useState } from "react";

import { MegaAnchor } from "@/components/marketing/mega-menu";
import { LocaleToggle, ThemeToggle } from "@/components/navigation/toggles";
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { useSession } from "@/hooks/use-session";
import { useI18n } from "@/i18n/provider";
import { roleHome } from "@/navigation/role-home";
import { megaNav } from "@/navigation/mega-nav";

export function MobileMenu({ defaultOpen = false }: { defaultOpen?: boolean }) {
  const { t, tr } = useI18n();
  const [open, setOpen] = useState(defaultOpen);
  const { isAuthenticated, user } = useSession();
  const close = () => setOpen(false);

  return (
    <Sheet open={open} onOpenChange={setOpen}>
      <SheetTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          aria-label={tr("Open menu")}
          className="min-h-11 min-w-11 lg:hidden"
        >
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

/** Mobile: the same structure as an accordion drawer, never a squeezed mega menu. */
function MegaMenuMobile({ onNavigate }: { onNavigate: () => void }) {
  const { tr } = useI18n();
  const direct = megaNav.filter((s) => !s.columns);
  const grouped = megaNav.filter((s) => s.columns);

  return (
    <div>
      <Accordion type="single" collapsible className="w-full">
        {grouped.map((section) => (
          <AccordionItem key={section.id} value={section.id}>
            <AccordionTrigger className="py-3 text-sm">{tr(section.label)}</AccordionTrigger>
            <AccordionContent>
              <div className="space-y-4 pb-2">
                {section.columns?.map((column) => (
                  <div key={column.heading}>
                    <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                      {tr(column.heading)}
                    </p>
                    <ul className="space-y-0.5">
                      {column.links.map((link) => (
                        <li key={link.label}>
                          <MegaAnchor
                            link={link}
                            onNavigate={onNavigate}
                            className="focus-ring flex min-h-11 items-center gap-2.5 rounded-md px-1 text-sm"
                          >
                            {link.icon ? (
                              <link.icon className="size-4 text-primary" aria-hidden />
                            ) : null}
                            {tr(link.label)}
                          </MegaAnchor>
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            </AccordionContent>
          </AccordionItem>
        ))}
      </Accordion>

      <nav aria-label={tr("Mobile")} className="flex flex-col">
        {direct.map((section) => (
          <Link
            key={section.id}
            to={section.to!}
            onClick={onNavigate}
            className="flex min-h-11 items-center border-b border-border text-sm"
          >
            {tr(section.label)}
          </Link>
        ))}
      </nav>
    </div>
  );
}
