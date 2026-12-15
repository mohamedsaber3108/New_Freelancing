import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

export type TimelineItem = {
  id: string;
  title: ReactNode;
  /** Already formatted for the active locale by the caller. */
  at?: ReactNode;
  detail?: ReactNode;
};

/**
 * The one timeline: an ordered list of events, newest or oldest first as the caller sorts them.
 * Uses logical spacing (border-s, ps) so it mirrors in right-to-left.
 */
export function Timeline({ items, className }: { items: TimelineItem[]; className?: string }) {
  return (
    <ol className={cn("space-y-3 border-s border-border ps-4", className)}>
      {items.map((item) => (
        <li key={item.id} className="relative text-sm">
          <span aria-hidden className="absolute -start-[1.3rem] top-1.5 size-2 rounded-full bg-primary" />
          <p className="font-medium">
            <bdi dir="auto">{item.title}</bdi>
          </p>
          {item.at ? <p className="text-xs text-muted-foreground">{item.at}</p> : null}
          {item.detail ? (
            <p className="text-muted-foreground">
              <bdi dir="auto">{item.detail}</bdi>
            </p>
          ) : null}
        </li>
      ))}
    </ol>
  );
}
