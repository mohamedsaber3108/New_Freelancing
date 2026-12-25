/** The quick assistant popover; loaded by DalelQuickAssistant (quick-assistant.tsx) on first use. */
import { useNavigate } from "@tanstack/react-router";
import { ArrowRight, CornerDownLeft } from "lucide-react";
import { useState } from "react";

import { DalelMark } from "@/components/brand/dalel-mark";
import { Button } from "@/components/ui/button";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { Textarea } from "@/components/ui/textarea";
import { useEngagementStore } from "@/stores/engagement-store";
import { cn } from "@/lib/utils";
import { useTr } from "@/i18n/provider";

const PROMPTS = [
  "I need a mobile app for my startup.",
  "I want to build a marketing team.",
  "I need to automate our customer support.",
];

export function QuickAssistantPopover({
  variant = "nav",
  className,
  defaultOpen = false,
}: {
  variant?: "nav" | "icon";
  className?: string;
  defaultOpen?: boolean;
}) {
  const tr = useTr();
  const [open, setOpen] = useState(defaultOpen);
  const [value, setValue] = useState("");
  const navigate = useNavigate();
  const setSeed = useEngagementStore((s) => s.setSeed);

  const go = (text: string, full = false) => {
    const clean = text.trim();
    if (clean) setSeed(clean);
    setOpen(false);
    setValue("");
    void navigate({ to: full || !clean ? "/dalel" : "/discover" });
  };

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        {variant === "icon" ? (
          <Button
            variant="ghost"
            size="icon"
            aria-label={tr("Ask Dalel")}
            className={cn("min-h-9 min-w-9", className)}
          >
            <DalelMark className="size-4" />
          </Button>
        ) : (
          <Button variant="ghost" size="sm" className={cn("gap-2", className)}>
            <DalelMark className="size-4" />
            {tr("Dalel")}
          </Button>
        )}
      </PopoverTrigger>
      <PopoverContent align="end" className="w-[22rem] p-4">
        <div className="flex items-center gap-2">
          <DalelMark className="size-4 text-primary" tone="brand" />
          <p className="text-sm font-semibold">{tr("Ask Dalel")}</p>
        </div>
        <p className="mt-1.5 text-xs text-muted-foreground">
          {tr("What are you trying to achieve? Dalel finds the right way to get it done.")}
        </p>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            go(value);
          }}
          className="mt-3"
        >
          <label htmlFor="dalel-quick" className="sr-only">
            {tr("What are you trying to achieve?")}
          </label>
          <Textarea
            id="dalel-quick"
            rows={3}
            value={value}
            onChange={(e) => setValue(e.target.value)}
            placeholder={tr("e.g. I need to redesign my website")}
            className="resize-none text-sm"
          />
          <Button type="submit" size="sm" className="mt-2 w-full" disabled={!value.trim()}>
            {tr("Ask Dalel")}
            <CornerDownLeft className="size-4 rtl:-scale-x-100" aria-hidden />
          </Button>
        </form>
        <ul className="mt-3 space-y-1">
          {PROMPTS.map((prompt) => (
            <li key={prompt}>
              <button
                type="button"
                onClick={() => go(tr(prompt))}
                className="focus-ring w-full rounded-md px-2 py-1.5 text-start text-xs text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
              >
                {tr(prompt)}
              </button>
            </li>
          ))}
        </ul>
        <Button variant="outline" size="sm" className="mt-3 w-full" onClick={() => go("", true)}>
          {tr("Open full Dalel")}
          <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
        </Button>
      </PopoverContent>
    </Popover>
  );
}
