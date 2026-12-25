/**
 * Dalel quick assistant: a compact entry point in navigation. It captures the
 * goal and hands off to the full guide — it is not a chat window.
 *
 * The button is all a page loads; the popover (and its positioning code) loads on the first press
 * and opens at once (spec 14 task 7).
 */
import { Suspense, lazy, useState } from "react";

import { DalelMark } from "@/components/brand/dalel-mark";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { useTr } from "@/i18n/provider";

const QuickAssistantPopover = lazy(() =>
  import("./quick-assistant-popover").then((mod) => ({ default: mod.QuickAssistantPopover })),
);

export function DalelQuickAssistant({
  variant = "nav",
  className,
}: {
  variant?: "nav" | "icon";
  className?: string;
}) {
  const tr = useTr();
  const [requested, setRequested] = useState(false);
  const open = () => setRequested(true);
  const button =
    variant === "icon" ? (
      <Button
        variant="ghost"
        size="icon"
        aria-label={tr("Ask Dalel")}
        aria-haspopup="dialog"
        className={cn("min-h-9 min-w-9", className)}
        onClick={open}
      >
        <DalelMark className="size-4" />
      </Button>
    ) : (
      <Button
        variant="ghost"
        size="sm"
        aria-haspopup="dialog"
        className={cn("gap-2", className)}
        onClick={open}
      >
        <DalelMark className="size-4" />
        {tr("Dalel")}
      </Button>
    );
  if (!requested) return button;
  return (
    <Suspense fallback={button}>
      <QuickAssistantPopover variant={variant} {...(className ? { className } : {})} defaultOpen />
    </Suspense>
  );
}
