import { Info } from "lucide-react";

import { useI18n } from "@/i18n/provider";

/** Shown when the backend answers `mode_fallback: true`: semantic search was asked for but not used. */
export function SemanticFallbackBanner() {
  const { tr } = useI18n();
  return (
    <div
      role="status"
      className="flex items-start gap-2 rounded-lg border border-border bg-muted/60 px-4 py-3 text-sm"
    >
      <Info className="mt-0.5 size-4 shrink-0 text-muted-foreground" aria-hidden />
      <p>{tr("Semantic search is unavailable. Showing keyword results.")}</p>
    </div>
  );
}
