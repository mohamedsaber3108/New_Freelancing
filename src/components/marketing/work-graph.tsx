import { Boxes, Building2, Store, Target, Users } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import { useTr } from "@/i18n/provider";

type Module = {
  id: string;
  label: string;
  meta: string;
  icon: typeof Users;
};

const inputs: Module[] = [
  { id: "talent", label: "Talent", meta: "Individual experts", icon: Users },
  { id: "services", label: "Services", meta: "Packaged scope", icon: Store },
  { id: "solutions", label: "Solutions", meta: "Outcome programs", icon: Target },
  { id: "teams", label: "Teams", meta: "Assembled squads", icon: Boxes },
  { id: "vendors", label: "Vendors", meta: "Companies & agencies", icon: Building2 },
];

const routing = ["Understand", "Scope", "Price", "Route", "Verify"];

/**
 * Work Intelligence Graph — an architectural diagram of how a problem is routed
 * to a delivery shape and verified. Static, crisp and product-meaningful.
 */
export function WorkGraph({ className }: { className?: string }) {
  const tr = useTr();
  /** CSS-driven reveal: reliable during SSR hydration, respects reduced motion. */
  const rise = (delay: number) => ({
    className: "animate-fade-in",
    style: { animationDelay: `${delay}s`, animationFillMode: "both" as const },
  });

  return (
    <div
      aria-hidden
      className={cn(
        "relative w-full max-w-xl select-none rounded-lg border border-border bg-card p-5 shadow-soft sm:p-6",
        className,
      )}
    >
      <div className="pointer-events-none absolute inset-0 bg-blueprint opacity-70" />

      <div className="relative space-y-5">
        <div {...rise(0)} className={cn("flex items-center justify-between gap-3", rise(0).className)}>
          <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-muted-foreground">
            {tr("Problem intake")}
          </p>
          <Badge variant="outline" className="rounded-full border-border px-2 py-0.5 text-[11px] font-normal text-muted-foreground">
            {tr("live")}
          </Badge>
        </div>

        <div {...rise(0.05)} className={cn("rounded-md border border-border bg-background p-3", rise(0.05).className)}>
          <p className="text-sm leading-relaxed">
            {"“"}{tr("We need to launch an ecommerce store in eight weeks.")}{"”"}
          </p>
        </div>

        <div {...rise(0.1)} className={cn("rounded-md bg-primary p-4 text-primary-foreground", rise(0.1).className)}>
          <p className="text-[11px] font-semibold uppercase tracking-[0.16em] opacity-70">
            {tr("AI routing layer")}
          </p>
          <ol className="mt-3 grid grid-cols-5 gap-1.5">
            {routing.map((step, index) => (
              <li key={step} className="min-w-0">
                <span className="block h-0.5 w-full rounded-full bg-primary-foreground/35" />
                <span className="mt-2 block truncate text-[10px] font-medium tracking-tight opacity-90">
                  {String(index + 1).padStart(2, "0")} {tr(step)}
                </span>
              </li>
            ))}
          </ol>
        </div>

        <div className="grid grid-cols-1 gap-px overflow-hidden rounded-md border border-border bg-border sm:grid-cols-2">
          {inputs.map((module, index) => (
            <div
              key={module.id}
              {...rise(0.16 + index * 0.05)}
              className={cn(
                "flex min-w-0 items-center gap-3 bg-card px-3 py-3",
                rise(0).className,
              )}
            >
              <span className="grid size-8 shrink-0 place-items-center rounded-sm bg-accent text-accent-foreground">
                <module.icon className="size-4" />
              </span>
              <span className="min-w-0">
                <span className="block truncate text-xs font-semibold">{tr(module.label)}</span>
                <span className="block truncate text-[11px] text-muted-foreground">
                  {tr(module.meta)}
                </span>
              </span>
            </div>
          ))}
          <div
            {...rise(0.42)}
            className={cn(
              "flex min-w-0 items-center gap-3 bg-accent px-3 py-3 text-accent-foreground",
              rise(0).className,
            )}
          >
            <span className="text-xs font-semibold">{tr("Verified outcome")}</span>
          </div>
        </div>
      </div>
    </div>
  );
}
