"use client";

import * as React from "react";
import * as ProgressPrimitive from "@radix-ui/react-progress";

import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";

const Progress = React.forwardRef<
  React.ElementRef<typeof ProgressPrimitive.Root>,
  React.ComponentPropsWithoutRef<typeof ProgressPrimitive.Root>
>(({ className, value, ...props }, ref) => {
  const { tr } = useI18n();
  // A progress bar needs a name (axe aria-progressbar-name). Callers that know better pass their own.
  const named =
    props["aria-label"] || props["aria-labelledby"]
      ? props
      : { ...props, "aria-label": tr("Progress") };
  return (
    <ProgressPrimitive.Root
      ref={ref}
      className={cn("relative h-2 w-full overflow-hidden rounded-full bg-primary/20", className)}
      {...named}
    >
      <ProgressPrimitive.Indicator
        className="h-full w-full flex-1 bg-primary transition-all"
        style={{ transform: `translateX(-${100 - (value || 0)}%)` }}
      />
    </ProgressPrimitive.Root>
  );
});
Progress.displayName = ProgressPrimitive.Root.displayName;

export { Progress };
