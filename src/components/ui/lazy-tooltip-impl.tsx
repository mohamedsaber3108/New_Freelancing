import type { ReactElement, ReactNode } from "react";

import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "./tooltip";

/** Loaded by LazyTooltip (lazy-tooltip.tsx). Carries its own provider: the app root has none. */
export function TooltipImpl({
  content,
  defaultOpen,
  children,
}: {
  content: ReactNode;
  defaultOpen: boolean;
  children: ReactElement;
}) {
  return (
    <TooltipProvider delayDuration={200}>
      <Tooltip defaultOpen={defaultOpen}>
        <TooltipTrigger asChild>{children}</TooltipTrigger>
        <TooltipContent>{content}</TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}
