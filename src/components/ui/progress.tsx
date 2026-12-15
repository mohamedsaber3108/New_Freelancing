"use client";

import * as React from "react";
import * as ProgressPrimitive from "@radix-ui/react-progress";

import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";

const Progress = React.forwardRef<
  React.ElementRef<typeof ProgressPrimitive.Root>,
  React.ComponentPropsWithoutRef<typeof ProgressPrimitive.Root>
>(({ className, value, ...props }, ref) => {
  const { t } = useI18n();
  // A progress bar always has a name: the caller's aria-label or aria-labelledby, else a generic one.
  const named = props["aria-label"] || props["aria-labelledby"];
  return (
    <ProgressPrimitive.Root
      ref={ref}
      value={value ?? null}
      {...(named ? {} : { "aria-label": t("common.progress") })}
      className={cn("relative h-2 w-full overflow-hidden rounded-full bg-primary/20", className)}
      {...props}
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
