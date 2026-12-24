/**
 * Breadcrumbs — a small, RTL-aware wrapper over the ui/breadcrumb primitives that takes a
 * simple items array. The last item is treated as the current page. Used on public feature
 * pages so users (and crawlers) always understand location and can navigate back.
 */
import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator,
} from "@/components/ui/breadcrumb";
import { ChevronRight } from "lucide-react";
import { Fragment } from "react";
import { useTr } from "@/i18n/provider";

export type Crumb = { label: string; href?: string };

export function Breadcrumbs({ items }: { items: Crumb[] }) {
  const tr = useTr();
  return (
    <Breadcrumb>
      <BreadcrumbList>
        {items.map((item, index) => {
          const isLast = index === items.length - 1;
          const isLink = !isLast && !!item.href;
          // The separator is itself an <li>, so it sits next to the item, not inside it
          // (an <li> inside an <li> is invalid HTML and React reports it as a hydration error).
          return (
            <Fragment key={`${item.label}-${index}`}>
              <BreadcrumbItem>
                {isLink ? (
                  <BreadcrumbLink href={item.href}>{tr(item.label)}</BreadcrumbLink>
                ) : (
                  <BreadcrumbPage>{tr(item.label)}</BreadcrumbPage>
                )}
              </BreadcrumbItem>
              {isLink ? (
                <BreadcrumbSeparator>
                  <ChevronRight className="rtl:rotate-180" />
                </BreadcrumbSeparator>
              ) : null}
            </Fragment>
          );
        })}
      </BreadcrumbList>
    </Breadcrumb>
  );
}
