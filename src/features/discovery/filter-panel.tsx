import { X } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Card } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Slider } from "@/components/ui/slider";
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import type { DiscoveryFilters } from "@/types/discovery";

import { filterGroups, type MultiFilterKey } from "./filter-config";
import { useTr } from "@/i18n/provider";

type FilterPanelProps = {
  filters: DiscoveryFilters;
  activeCount: number;
  onToggle: (key: MultiFilterKey, value: string) => void;
  onNumber: (key: "minRating" | "maxPrice" | "maxTeamSize", value: number | undefined) => void;
  onReset: () => void;
};

function FilterBody({ filters, activeCount, onToggle, onNumber, onReset }: FilterPanelProps) {
  const tr = useTr();
  const selected = (key: MultiFilterKey) => (filters[key] as string[] | undefined) ?? [];

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <p className="text-sm font-semibold">{tr("Filters")}</p>
        {activeCount > 0 ? (
          <Button variant="ghost" size="sm" onClick={onReset}>
            <X className="size-3.5" aria-hidden />
            {tr("Clear")}{" "}{activeCount}
          </Button>
        ) : null}
      </div>

      <Card className="space-y-4 border-border p-4 shadow-none">
        <div className="space-y-2">
          <Label className="text-xs">{tr("Minimum rating")}{": "}{filters.minRating ?? 0}</Label>
          <Slider
            value={[filters.minRating ?? 0]}
            min={0}
            max={5}
            step={0.5}
            onValueChange={([value]) => onNumber("minRating", value === 0 ? undefined : value)}
            aria-label={tr("Minimum rating")}
          />
        </div>
        <div className="space-y-2">
          <Label className="text-xs">
            {tr("Max price / budget")}{": "}{filters.maxPrice ? `$${filters.maxPrice.toLocaleString()}` : tr("Any")}
          </Label>
          <Slider
            value={[filters.maxPrice ?? 60000]}
            min={100}
            max={60000}
            step={100}
            onValueChange={([value]) =>
              onNumber("maxPrice", value === undefined || value >= 60000 ? undefined : value)
            }
            aria-label={tr("Maximum price")}
          />
        </div>
        <div className="space-y-2">
          <Label className="text-xs">
            {tr("Max team size")}{": "}{filters.maxTeamSize ? filters.maxTeamSize : tr("Any")}
          </Label>
          <Slider
            value={[filters.maxTeamSize ?? 12]}
            min={1}
            max={12}
            step={1}
            onValueChange={([value]) =>
              onNumber("maxTeamSize", value === undefined || value >= 12 ? undefined : value)
            }
            aria-label={tr("Maximum team size")}
          />
        </div>
      </Card>

      <Accordion type="multiple" defaultValue={["skills", "verification"]} className="w-full">
        {filterGroups.map((group) => {
          const active = selected(group.key);
          return (
            <AccordionItem key={group.key} value={group.key}>
              <AccordionTrigger className="text-sm">
                <span className="flex items-center gap-2">
                  {tr(group.label)}
                  {active.length > 0 ? (
                    <Badge variant="secondary" className="h-5 px-1.5 text-[11px]">
                      {active.length}
                    </Badge>
                  ) : null}
                </span>
              </AccordionTrigger>
              <AccordionContent>
                <div className="max-h-56 space-y-2 overflow-y-auto pe-1">
                  {group.options.map((option) => {
                    const id = `${group.key}-${option.value}`;
                    return (
                      <div key={option.value} className="flex items-center gap-2">
                        <Checkbox
                          id={id}
                          checked={active.includes(option.value)}
                          onCheckedChange={() => onToggle(group.key, option.value)}
                        />
                        <Label htmlFor={id} className="text-sm font-normal text-muted-foreground">
                          {tr(option.label)}
                        </Label>
                      </div>
                    );
                  })}
                </div>
              </AccordionContent>
            </AccordionItem>
          );
        })}
      </Accordion>
    </div>
  );
}

export function DiscoveryFilterSidebar(props: FilterPanelProps) {
  const tr = useTr();
  return (
    <aside className="hidden w-72 shrink-0 lg:block" aria-label={tr("Result filters")}>
      <div className="sticky top-40 max-h-[calc(100vh-11rem)] overflow-y-auto pe-2">
        <FilterBody {...props} />
      </div>
    </aside>
  );
}

export function DiscoveryFilterDrawer({
  open,
  onOpenChange,
  ...props
}: FilterPanelProps & { open: boolean; onOpenChange: (open: boolean) => void }) {
  const tr = useTr();
  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent side="bottom" className="max-h-[85vh] overflow-y-auto lg:hidden">
        <SheetHeader>
          <SheetTitle>{tr("Refine results")}</SheetTitle>
        </SheetHeader>
        <div className="px-4 pb-6">
          <FilterBody {...props} />
          <Button className="mt-4 w-full" onClick={() => onOpenChange(false)}>
            {tr("Show results")}
          </Button>
        </div>
      </SheetContent>
    </Sheet>
  );
}
