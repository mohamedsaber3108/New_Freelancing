import { motion } from "motion/react";
import { Bot, Check, CornerDownLeft, ShieldQuestion, Sparkles, Workflow, Zap } from "lucide-react";
import { useState, type FormEvent } from "react";

import { fadeUp, stagger } from "@/animations/presets";
import { useMotionVariants } from "@/animations/use-reduced-motion";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Panel } from "@/design-system/primitives";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";
import type { AIMessage, AISuggestion, AISuggestionKind } from "@/types";
import { useTr } from "@/i18n/provider";

const kindConfig: Record<
  AISuggestionKind,
  { icon: typeof Sparkles; className: string; labelKey: "ai.recommendation" | "ai.action" | "ai.automation" | "ai.approval_required" }
> = {
  recommendation: {
    icon: Sparkles,
    className: "border-primary/30 bg-primary/8 text-primary",
    labelKey: "ai.recommendation",
  },
  action: {
    icon: Zap,
    className: "border-info/40 bg-info/10 text-info",
    labelKey: "ai.action",
  },
  automation: {
    icon: Workflow,
    className: "border-border bg-accent text-accent-foreground",
    labelKey: "ai.automation",
  },

  approval_required: {
    icon: ShieldQuestion,
    className: "border-warning/40 bg-warning/12 text-warning",
    labelKey: "ai.approval_required",
  },
};

export function AIKindBadge({ kind }: { kind: AISuggestionKind }) {
  const { t } = useI18n();
  const config = kindConfig[kind];
  const Icon = config.icon;
  return (
    <Badge variant="outline" className={cn("gap-1", config.className)}>
      <Icon className="size-3" aria-hidden />
      {t(config.labelKey)}
    </Badge>
  );
}

export function AISuggestionCard({
  suggestion,
  onAccept,
}: {
  suggestion: AISuggestion;
  onAccept?: ((id: string) => void) | undefined;
}) {
  const tr = useTr();
  const item = useMotionVariants(fadeUp);
  const needsApproval = suggestion.kind === "approval_required";
  return (
    <motion.div variants={item}>
      <Panel
        className={cn(
          "flex h-full flex-col gap-3 border-s-2",
          needsApproval ? "border-s-warning" : "border-s-primary",
        )}
      >
        <div className="flex items-start justify-between gap-2">
          <AIKindBadge kind={suggestion.kind} />
          <span className="text-xs text-muted-foreground">{suggestion.confidence}{"% "}{tr("confidence")}</span>
        </div>
        <div className="space-y-1">
          <p className="font-medium leading-snug">{tr(suggestion.title)}</p>
          <p className="text-sm text-muted-foreground">{suggestion.detail}</p>
        </div>
        <div className="mt-auto flex items-center justify-between border-t border-border pt-3">
          <span className="text-xs text-muted-foreground">{suggestion.impact}</span>
          <Button
            size="sm"
            variant={needsApproval ? "outline" : "default"}
            onClick={() => onAccept?.(suggestion.id)}
          >
            {needsApproval ? tr("Review & approve") : tr("Apply")}
            <Check className="size-4" aria-hidden />
          </Button>
        </div>
      </Panel>
    </motion.div>
  );
}

export function AISuggestionList({
  suggestions,
  onAccept,
}: {
  suggestions: AISuggestion[];
  onAccept?: ((id: string) => void) | undefined;
}) {
  const variants = useMotionVariants(stagger(0.05));
  return (
    <motion.div
      initial="hidden"
      animate="visible"
      variants={variants}
      className="grid gap-3 sm:grid-cols-2"
    >
      {suggestions.map((s) => (
        <AISuggestionCard key={s.id} suggestion={s} onAccept={onAccept} />
      ))}
    </motion.div>
  );
}

export function AIThinkingState() {
  const { t } = useI18n();
  return (
    <div className="flex items-center gap-3 rounded-xl border border-primary/20 bg-primary/5 px-4 py-3">
      <Bot className="size-4 text-primary" aria-hidden />
      <p className="text-sm text-muted-foreground">{t("ai.thinking")}</p>
      <span className="flex gap-1" aria-hidden>
        {[0, 1, 2].map((i) => (
          <span
            key={i}
            className="size-1.5 animate-pulse rounded-full bg-primary"
            style={{ animationDelay: `${i * 140}ms` }}
          />
        ))}
      </span>
    </div>
  );
}

export function AIChatBubble({ message }: { message: AIMessage }) {
  const tr = useTr();
  const isUser = message.role === "user";
  return (
    <div className={cn("flex gap-3", isUser && "flex-row-reverse")}>
      <Avatar className="size-8 shrink-0">
        <AvatarFallback
          className={cn(isUser ? "bg-secondary" : "bg-gradient-brand text-primary-foreground")}
        >
          {isUser ? tr("You") : <Bot className="size-4" aria-hidden />}
        </AvatarFallback>
      </Avatar>
      <div
        className={cn(
          "max-w-[80%] rounded-xl px-4 py-2.5 text-sm",
          isUser
            ? "bg-secondary text-secondary-foreground"
            : "border border-primary/20 bg-primary/5 text-foreground",
        )}
      >
        {message.content}
      </div>
    </div>
  );
}

export function AIComposer({
  onSubmit,
  isPending,
  placeholder,
}: {
  onSubmit: (value: string) => void;
  isPending?: boolean;
  placeholder?: string;
}) {
  const tr = useTr();
  const [value, setValue] = useState("");

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (!value.trim() || isPending) return;
    onSubmit(value.trim());
    setValue("");
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-2">
      <label htmlFor="ai-composer" className="sr-only">
        {tr("Describe your problem")}
      </label>
      <Textarea
        id="ai-composer"
        rows={3}
        value={value}
        onChange={(e) => setValue(e.target.value)}
        placeholder={placeholder ?? tr("Describe the problem or goal in your own words…")}
        className="resize-none"
      />
      <div className="flex items-center justify-between">
        <p className="text-xs text-muted-foreground">
          {tr("AI drafts scope and pricing. You always approve before anything is committed.")}
        </p>
        <Button type="submit" size="sm" disabled={isPending || !value.trim()}>
          {isPending ? tr("Analysing…") : tr("Send")}
          <CornerDownLeft className="size-4 rtl:-scale-x-100" aria-hidden />
        </Button>
      </div>
    </form>
  );
}
