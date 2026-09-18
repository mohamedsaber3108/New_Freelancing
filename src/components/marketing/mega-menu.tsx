import { Link } from "@tanstack/react-router";
import { ArrowRight, ChevronDown } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";
import { megaNav, type MegaLink, type MegaSection } from "@/navigation/mega-nav";

/** Some entries carry a seeded search query; the rest are plain destinations. */
function MegaAnchor({
  link,
  className,
  onNavigate,
  children,
}: {
  link: MegaLink;
  className?: string;
  onNavigate: () => void;
  children: React.ReactNode;
}) {
  if (link.search) {
    return (
      <Link to="/search" search={link.search} onClick={onNavigate} className={className}>
        {children}
      </Link>
    );
  }
  return (
    <Link to={link.to} onClick={onNavigate} className={className}>
      {children}
    </Link>
  );
}

function Panel({ section, onNavigate }: { section: MegaSection; onNavigate: () => void }) {
  const { tr } = useI18n();
  return (
    <div
      className={cn(
        "grid gap-8 p-6",
        section.feature ? "lg:grid-cols-[repeat(2,minmax(0,1fr))_18rem]" : "lg:grid-cols-2",
      )}
    >
      {section.columns?.map((column) => (
        <div key={column.heading}>
          <p className="mb-3 text-[11px] font-semibold uppercase tracking-[0.12em] text-muted-foreground">
            {tr(column.heading)}
          </p>
          <ul className="space-y-0.5">
            {column.links.map((link) => {
              const Icon = link.icon;
              return (
                <li key={link.label}>
                  <MegaAnchor
                    link={link}
                    onNavigate={onNavigate}
                    className="focus-ring group/link flex items-start gap-3 rounded-md p-2 transition-colors hover:bg-muted"
                  >
                    {Icon ? (
                      <Icon className="mt-0.5 size-4 shrink-0 text-primary" aria-hidden />
                    ) : null}
                    <span className="min-w-0">
                      <span className="block text-sm font-medium">{tr(link.label)}</span>
                      {link.description ? (
                        <span className="block text-xs leading-relaxed text-muted-foreground">
                          {tr(link.description)}
                        </span>
                      ) : null}
                    </span>
                  </MegaAnchor>
                </li>
              );
            })}
          </ul>
        </div>
      ))}

      {section.feature ? (
        <div className="flex flex-col justify-between rounded-lg border border-border bg-surface-2 p-5">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-primary">
              {tr(section.feature.eyebrow)}
            </p>
            <p className="mt-2 text-balance text-base font-semibold tracking-[-0.01em]">
              {tr(section.feature.title)}
            </p>
            <p className="mt-2 text-xs leading-relaxed text-muted-foreground">{tr(section.feature.body)}</p>
          </div>
          <Link
            to={section.feature.to}
            onClick={onNavigate}
            className="focus-ring mt-5 inline-flex items-center gap-1.5 rounded-md text-sm font-medium text-primary"
          >
            {tr(section.feature.cta)}
            <ArrowRight className="size-3.5 rtl:rotate-180" aria-hidden />
          </Link>
        </div>
      ) : null}
    </div>
  );
}

/** Desktop mega navigation: hover/focus opens a structured panel. */
export function MegaMenu() {
  const { tr } = useI18n();
  const [open, setOpen] = useState<string | null>(null);
  const closeTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => () => { if (closeTimer.current) clearTimeout(closeTimer.current); }, []);

  const schedule = (id: string | null) => {
    if (closeTimer.current) clearTimeout(closeTimer.current);
    if (id === null) closeTimer.current = setTimeout(() => setOpen(null), 120);
    else setOpen(id);
  };

  return (
    <nav
      aria-label="Primary"
      className="hidden lg:block"
      onMouseLeave={() => schedule(null)}
      onKeyDown={(e) => {
        if (e.key === "Escape") setOpen(null);
      }}
    >
      <ul className="flex items-center gap-0.5">
        {megaNav.map((section) => {
          const isOpen = open === section.id;
          if (section.to && !section.columns) {
            return (
              <li key={section.id}>
                <Link
                  to={section.to}
                  onMouseEnter={() => schedule(null)}
                  className="focus-ring whitespace-nowrap rounded-md px-3 py-2 text-sm text-muted-foreground transition-colors hover:text-foreground"
                  activeProps={{ className: "text-foreground font-medium" }}
                >
                  {tr(section.label)}
                </Link>
              </li>
            );
          }
          return (
            <li key={section.id}>
              <button
                type="button"
                aria-expanded={isOpen}
                onMouseEnter={() => schedule(section.id)}
                onFocus={() => schedule(section.id)}
                onClick={() => setOpen(isOpen ? null : section.id)}
                className={cn(
                  "focus-ring inline-flex items-center gap-1 whitespace-nowrap rounded-md px-3 py-2 text-sm transition-colors",
                  isOpen ? "text-foreground" : "text-muted-foreground hover:text-foreground",
                )}
              >
                {tr(section.label)}
                <ChevronDown
                  className={cn("size-3.5 transition-transform duration-200", isOpen && "rotate-180")}
                  aria-hidden
                />
              </button>
            </li>
          );
        })}
      </ul>

      {megaNav.map((section) =>
        section.columns ? (
          <div
            key={section.id}
            hidden={open !== section.id}
            onMouseEnter={() => schedule(section.id)}
            className={cn(
              "absolute inset-x-0 top-full z-40 border-b border-border bg-background shadow-xs2",
              open === section.id && "animate-fade-in",
            )}
          >
            <div className="mx-auto w-full max-w-7xl px-4 sm:px-6">
              <Panel section={section} onNavigate={() => setOpen(null)} />
            </div>
          </div>
        ) : null,
      )}
    </nav>
  );
}

/** Mobile: the same structure as an accordion drawer, never a squeezed mega menu. */
export function MegaMenuMobile({ onNavigate }: { onNavigate: () => void }) {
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
                            {link.icon ? <link.icon className="size-4 text-primary" aria-hidden /> : null}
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

      <nav aria-label="Mobile" className="flex flex-col">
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
