/**
 * One-time contextual hint. Shown the first time someone reaches a surface,
 * dismissible, and never shown again. Not a chain of tooltips.
 */
import { Lightbulb, X } from "lucide-react";

import { Button } from "@/components/ui/button";
import { useGuidanceStore } from "@/stores/guidance-store";
import { useTr } from "@/i18n/provider";

export function FirstUseHint({
  id,
  title,
  body,
}: {
  id: string;
  title: string;
  body: string;
}) {
  const tr = useTr();
  const dismissed = useGuidanceStore((s) => s.dismissedHints.includes(id));
  const dismissHint = useGuidanceStore((s) => s.dismissHint);

  if (dismissed) return null;

  return (
    <div className="flex items-start gap-3 rounded-lg border border-primary/20 bg-primary/5 p-3">
      <Lightbulb className="mt-0.5 size-4 shrink-0 text-primary" aria-hidden />
      <div className="min-w-0 flex-1">
        <p className="text-sm font-medium">{tr(title)}</p>
        <p className="mt-0.5 text-xs text-muted-foreground">{tr(body)}</p>
      </div>
      <Button
        variant="ghost"
        size="icon"
        className="size-7 shrink-0"
        aria-label={tr("Dismiss hint")}
        onClick={() => dismissHint(id)}
      >
        <X className="size-3.5" aria-hidden />
      </Button>
    </div>
  );
}
