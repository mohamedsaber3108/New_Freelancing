/**
 * AI refinement of a deterministic answer (Spec 05). The baseline shows at once. If a model run
 * finishes with an answer, the text swaps to it with a "Drafted with AI" badge and a Revert
 * button that brings the original back. A failed, empty or slow run changes nothing on screen.
 */
import { Sparkles, Undo2 } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useEffect, useRef, useState, type ReactNode } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useAiRun } from "@/hooks/use-ai-run";
import { useI18n } from "@/i18n/provider";

/** The mandatory label on any AI-generated text (requirement 4.3). */
export function AiDisclosureBadge({ className }: { className?: string }) {
  const { tr } = useI18n();
  return (
    <Badge variant="outline" className={`gap-1 ${className ?? ""}`} data-testid="ai-disclosure">
      <Sparkles className="size-3" aria-hidden />
      {tr("Drafted with AI")}
    </Badge>
  );
}

type Props<T> = {
  /** From the API: `ai.runId`. Null or undefined when no model was queued. */
  runId: string | null | undefined;
  /** What to show while waiting, after Revert, and when the run brings nothing. */
  baseline: ReactNode;
  /** Turn the refined payload into what to show. Return null when it has nothing to show. */
  render: (refined: T) => ReactNode;
  /** Called when the user keeps or reverts the AI version (e.g. to save the chosen text). */
  onChoose?: (choice: "ai" | "baseline", refined: T | null) => void;
};

export function AiRefined<T>({ runId, baseline, render, onChoose }: Props<T>) {
  const { tr } = useI18n();
  const { refined, isPending } = useAiRun<T>(runId);
  const [reverted, setReverted] = useState(false);
  const shown = refined !== null && refined !== undefined && !reverted ? render(refined) : null;
  const usingAi = shown !== null && shown !== undefined && shown !== false;

  // Tell the parent once when an AI answer arrives, so the saved data matches what is shown.
  const announced = useRef<unknown>(null);
  useEffect(() => {
    if (refined && !reverted && announced.current !== refined) {
      announced.current = refined;
      onChoose?.("ai", refined);
    }
  }, [refined, reverted, onChoose]);

  const choose = (choice: "ai" | "baseline") => {
    setReverted(choice === "baseline");
    onChoose?.(choice, refined ?? null);
  };

  return (
    <div className="space-y-2" data-testid="ai-refined" aria-busy={isPending}>
      <AnimatePresence mode="wait" initial={false}>
        <motion.div
          key={usingAi ? "ai" : "baseline"}
          initial={{ opacity: 0, y: 4 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.18 }}
        >
          {usingAi ? shown : baseline}
        </motion.div>
      </AnimatePresence>
      {isPending ? (
        <p className="text-xs text-muted-foreground" role="status">
          {tr("Refining with AI…")}
        </p>
      ) : null}
      {usingAi ? (
        <div className="flex flex-wrap items-center gap-2">
          <AiDisclosureBadge />
          <Button variant="ghost" size="sm" onClick={() => choose("baseline")}>
            <Undo2 className="size-3.5 rtl:-scale-x-100" aria-hidden />
            {tr("Revert to the original")}
          </Button>
        </div>
      ) : null}
      {refined && reverted ? (
        <Button variant="ghost" size="sm" onClick={() => choose("ai")}>
          <Sparkles className="size-3.5" aria-hidden />
          {tr("Use the AI version")}
        </Button>
      ) : null}
    </div>
  );
}
