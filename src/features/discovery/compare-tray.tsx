import { useState } from "react";
import { money } from "@/design-system/money-text";
import { GitCompareArrows, X } from "lucide-react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { MAX_COMPARE_ITEMS, useDiscoveryStore } from "@/stores/discovery-store";
import type { ComparePoints, DiscoveryItem } from "@/types/discovery";

/**
 * Compare v2 (Spec 11 req 3.1): price, rating, availability, relevant work and the match reasons
 * come from the item's own fields. Text rows (evidence, outcome, risk...) only show when the card
 * carries them. A missing value shows a dash, never a guess.
 */
type Row = { key: string; label: string; value: (item: DiscoveryItem) => string };

const priceText = (item: DiscoveryItem) =>
  item.price
    ? `${money(Number(item.price.amount), item.price.currency, undefined)}${item.priceSuffix}`
    : "";

const BASE_ROWS: Row[] = [
  { key: "price", label: "Price", value: (i) => priceText(i) || i.compare?.price || "" },
  {
    key: "rating",
    label: "Rating",
    value: (i) => (i.reviewCount ? `${i.rating.toFixed(1)} (${i.reviewCount})` : ""),
  },
  {
    key: "availability",
    label: "Availability",
    value: (i) => i.compare?.availability || String(i.facets?.availability ?? ""),
  },
  {
    key: "work",
    label: "Relevant work",
    value: (i) =>
      i.talent?.completedProjects ? String(i.talent.completedProjects) : i.compare?.evidence || "",
  },
  {
    key: "reasons",
    label: "Why it matches",
    value: (i) => i.matchReasons.map((r) => r.label).join(" · "),
  },
];

const TEXT_ROWS: { key: keyof ComparePoints; label: string }[] = [
  { key: "skills", label: "Skills" },
  { key: "experience", label: "Experience" },
  { key: "outcome", label: "Outcome" },
  { key: "risk", label: "Risk" },
  { key: "timeline", label: "Timeline" },
];

function rowsFor(items: DiscoveryItem[]): Row[] {
  const text = TEXT_ROWS.filter((r) => items.some((i) => i.compare?.[r.key])).map((r) => ({
    key: r.key,
    label: r.label,
    value: (i: DiscoveryItem) => i.compare?.[r.key] ?? "",
  }));
  return [...BASE_ROWS, ...text];
}

/** The side-by-side table. A value the card does not carry shows a dash, never a guess. */
export function ComparisonTable({ items }: { items: DiscoveryItem[] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[640px] border-collapse text-sm">
        <thead>
          <tr>
            <th className="w-32 p-2 text-start text-xs font-medium text-muted-foreground">
              Criteria
            </th>
            {items.map((item) => (
              <th key={item.id} className="p-2 text-start align-bottom">
                <span className="block font-semibold">{item.title}</span>
                <span className="block text-xs font-normal text-muted-foreground">
                  {item.subtitle}
                </span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rowsFor(items).map((row) => (
            <tr key={row.key} className="border-t border-border align-top">
              <th scope="row" className="p-2 text-start text-xs font-medium text-muted-foreground">
                {row.label}
              </th>
              {items.map((item) => (
                <td key={item.id} className="p-2 text-xs text-foreground">
                  {row.value(item) || "—"}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function CompareTray() {
  const compare = useDiscoveryStore((s) => s.compare);
  const toggleCompare = useDiscoveryStore((s) => s.toggleCompare);
  const clearCompare = useDiscoveryStore((s) => s.clearCompare);
  const [open, setOpen] = useState(false);

  if (compare.length === 0) return null;

  return (
    <>
      <div className="fixed inset-x-0 bottom-0 z-40 border-t border-border bg-background/95 px-4 py-3 backdrop-blur-xl">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-3">
          <p className="text-sm font-medium">
            Comparing {compare.length}/{MAX_COMPARE_ITEMS}
          </p>
          <div className="flex flex-1 flex-wrap gap-2">
            {compare.map((item) => (
              <span
                key={item.id}
                className="inline-flex items-center gap-1 rounded-full bg-muted px-3 py-1 text-xs"
              >
                {item.title}
                <button
                  type="button"
                  className="focus-ring rounded-full"
                  aria-label={`Remove ${item.title} from compare`}
                  onClick={() => toggleCompare(item)}
                >
                  <X className="size-3" aria-hidden />
                </button>
              </span>
            ))}
          </div>
          <Button variant="ghost" size="sm" onClick={clearCompare}>
            Clear
          </Button>
          <Button size="sm" onClick={() => setOpen(true)} disabled={compare.length < 2}>
            <GitCompareArrows className="size-4" aria-hidden />
            Compare
          </Button>
        </div>
      </div>

      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="max-w-4xl">
          <DialogHeader>
            <DialogTitle>Side-by-side comparison</DialogTitle>
            <DialogDescription>
              Evidence, outcome and risk sit next to price so the cheapest option is never the
              default answer.
            </DialogDescription>
          </DialogHeader>
          <ComparisonTable items={compare} />
        </DialogContent>
      </Dialog>
    </>
  );
}
