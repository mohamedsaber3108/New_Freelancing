import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { AnimatePresence, motion } from "motion/react";
import { ArrowLeft, ArrowRight, Check } from "lucide-react";
import { useMemo, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { Panel, Text } from "@/design-system/primitives";
import { FormError } from "@/features/auth/form-parts";
import { onboardingFlows, type OnboardingQuestion } from "@/features/onboarding/config";
import { useServerErrors, useSubmitOnboarding } from "@/hooks/use-auth";
import { useAuthStore } from "@/stores/auth-store";
import { cn } from "@/lib/utils";
import type { Intent, OnboardingAnswers } from "@/types/auth";
import { useTr } from "@/i18n/provider";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/onboarding")({
  head: () => ({
    meta: [
      { title: headText("Set up your workspace — USAM") },
      { name: "description", content: headText("A few questions so discovery, matching and pricing fit the way you work.") },
      { property: "og:title", content: headText("Set up your workspace — USAM") },
      { property: "og:description", content: headText("Tailor discovery, matching and pricing to your needs.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: OnboardingPage,
});

function QuestionField({
  question,
  value,
  onChange,
}: {
  question: OnboardingQuestion;
  value: string | string[] | undefined;
  onChange: (next: string | string[]) => void;
}) {
  const tr = useTr();
  const id = `q-${question.id}`;

  if (question.type === "multi") {
    const selected = Array.isArray(value) ? value : [];
    return (
      <fieldset className="space-y-2">
        <legend className="text-sm font-medium">{tr(question.label)}</legend>
        <div className="flex flex-wrap gap-2">
          {(question.options ?? []).map((option) => {
            const active = selected.includes(option);
            return (
              <button
                key={option}
                type="button"
                aria-pressed={active}
                onClick={() =>
                  onChange(active ? selected.filter((s) => s !== option) : [...selected, option])
                }
                className={cn(
                  "focus-ring rounded-full border px-3.5 py-1.5 text-sm transition-colors",
                  active
                    ? "border-primary bg-primary/10 text-primary"
                    : "border-border text-muted-foreground hover:border-primary/40 hover:text-foreground",
                )}
              >
                {active ? <Check className="me-1.5 inline size-3.5" aria-hidden /> : null}
                {tr(option)}
              </button>
            );
          })}
        </div>
      </fieldset>
    );
  }

  return (
    <div className="space-y-2">
      <Label htmlFor={id}>
        {tr(question.label)}
        {question.optional ? <span className="ms-2 text-xs text-muted-foreground">{tr("Optional")}</span> : null}
      </Label>
      {question.type === "select" ? (
        <Select value={typeof value === "string" ? value : ""} onValueChange={onChange}>
          <SelectTrigger id={id}>
            <SelectValue placeholder={tr("Select an option")} />
          </SelectTrigger>
          <SelectContent>
            {(question.options ?? []).map((option) => (
              <SelectItem key={option} value={option}>
                {tr(option)}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      ) : question.type === "textarea" ? (
        <Textarea id={id} rows={4} value={typeof value === "string" ? value : ""} onChange={(e) => onChange(e.target.value)} />
      ) : (
        <Input id={id} value={typeof value === "string" ? value : ""} onChange={(e) => onChange(e.target.value)} />
      )}
      {question.hint ? <p className="text-xs text-muted-foreground">{tr(question.hint)}</p> : null}
    </div>
  );
}

function OnboardingPage() {
  const tr = useTr();
  const intent: Intent = useAuthStore((s) => s.intent) ?? "hire";
  const navigate = useNavigate();
  const submit = useSubmitOnboarding();
  const { error, capture, reset } = useServerErrors();

  const steps = onboardingFlows[intent];
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState<Record<string, string | string[]>>({});
  const step = steps[index]!;
  const progress = Math.round(((index + 1) / steps.length) * 100);

  const missing = useMemo(
    () =>
      step.questions.filter((q) => {
        if (q.optional) return false;
        const value = answers[q.id];
        return Array.isArray(value) ? value.length === 0 : !value;
      }),
    [step, answers],
  );

  const finish = async () => {
    reset();
    try {
      await submit.mutateAsync({ intent, answers: answers as OnboardingAnswers });
      void navigate({ to: "/profile-setup" });
    } catch (raw) {
      capture(raw);
    }
  };

  const next = () => {
    if (index < steps.length - 1) setIndex((i) => i + 1);
    else void finish();
  };

  return (
    <div className="min-h-screen bg-muted/30 py-10">
      <div className="mx-auto w-full max-w-3xl px-4 sm:px-6">
        <div className="space-y-2">
          <Text token="caption">{tr("Step")}{" "}{index + 1}{" "}{tr("of")}{" "}{steps.length}</Text>
          <Progress value={progress} aria-label={tr("Setup progress")} />
        </div>

        <Panel className="mt-6">
          <AnimatePresence mode="wait">
            <motion.div
              key={step.id}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.25 }}
              className="space-y-6"
            >
              <div className="space-y-1.5">
                <h1 className="text-2xl font-semibold tracking-tight">{tr(step.title)}</h1>
                <p className="text-sm text-muted-foreground">{tr(step.body)}</p>
              </div>

              <div className="space-y-5">
                {step.questions.map((question) => (
                  <QuestionField
                    key={question.id}
                    question={question}
                    value={answers[question.id]}
                    onChange={(next) => setAnswers((prev) => ({ ...prev, [question.id]: next }))}
                  />
                ))}
              </div>
            </motion.div>
          </AnimatePresence>

          {error ? (
            <div className="mt-6">
              <FormError error={error} />
            </div>
          ) : null}

          <div className="mt-8 flex flex-wrap items-center justify-between gap-3 border-t border-border pt-6">
            <Button variant="ghost" onClick={() => setIndex((i) => Math.max(0, i - 1))} disabled={index === 0}>
              <ArrowLeft className="size-4 rtl:rotate-180" aria-hidden />
              {tr("Back")}
            </Button>
            <div className="flex items-center gap-3">
              <Button variant="ghost" onClick={() => void navigate({ to: "/profile-setup" })}>
                {tr("Finish later")}
              </Button>
              <Button onClick={next} disabled={missing.length > 0 || submit.isPending}>
                {index === steps.length - 1 ? (submit.isPending ? tr("Saving…") : tr("Finish setup")) : tr("Continue")}
                <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
              </Button>
            </div>
          </div>
          {missing.length > 0 ? (
            <p className="mt-3 text-end text-xs text-muted-foreground">
              {tr("Answer")}{" "}{missing.length}{" "}{tr("more")}{" "}{missing.length === 1 ? tr("question") : tr("questions")}{" "}{tr("to continue.")}
            </p>
          ) : null}
        </Panel>
      </div>
    </div>
  );
}
