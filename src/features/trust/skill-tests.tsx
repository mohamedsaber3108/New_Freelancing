/**
 * Skill tests (Spec 09 task 5). Lists active tests, runs one with a timer, saves answers as you
 * go, and shows your own result. The deadline is the server's: the clock here only counts down to
 * it, corrected by the server time the API returns. Results are private; a pass shows a public
 * "Skill-tested" badge on the profile.
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useMemo, useRef, useState } from "react";

import { AsyncState, CardSkeleton, EmptyState } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Panel } from "@/design-system/primitives";
import { useI18n } from "@/i18n/provider";
import { AppShell } from "@/layouts/app-shell";
import { IS_MOCK_TRANSPORT, toApiError } from "@/services/api-client";
import { trustService, type AttemptResult, type AttemptView } from "@/services/trust";

import { clockOffsetMs, clockParts, secondsLeft } from "./countdown";

type Answers = Record<string, string | string[]>;

function useCountdown(expiresAt: string, serverNow: string) {
  // Offset between the server clock and this device, measured once when the attempt loads.
  const offset = useMemo(() => clockOffsetMs(serverNow, Date.now()), [serverNow]);
  const [left, setLeft] = useState(() => secondsLeft(expiresAt, offset, Date.now()));
  useEffect(() => {
    const id = window.setInterval(() => setLeft(secondsLeft(expiresAt, offset, Date.now())), 1000);
    return () => window.clearInterval(id);
  }, [expiresAt, offset]);
  return left;
}

function Taking({ attempt, onDone }: { attempt: AttemptView; onDone: (r: AttemptResult) => void }) {
  const { tr, locale, formatNumber } = useI18n();
  const [answers, setAnswers] = useState<Answers>(() =>
    Object.fromEntries(
      attempt.questions.filter((q) => q.answer !== null).map((q) => [q.id, q.answer as string | string[]]),
    ),
  );
  const seconds = useCountdown(attempt.expiresAt, attempt.serverNow);
  const save = useMutation({ mutationFn: (a: Answers) => trustService.saveAnswers(attempt.id, a) });
  const submit = useMutation({
    mutationFn: () => trustService.submitAttempt(attempt.id, answers),
    onSuccess: onDone,
  });
  const submitted = useRef(false);
  useEffect(() => {
    if (seconds === 0 && !submitted.current) {
      submitted.current = true;
      submit.mutate();
    }
  }, [seconds, submit]);
  const set = (id: string, value: string | string[]) => {
    const next = { ...answers, [id]: value };
    setAnswers(next);
    save.mutate({ [id]: value });
  };
  const parts = clockParts(seconds);
  const mm = formatNumber(parts.minutes);
  const ss = formatNumber(parts.seconds).padStart(2, locale === "ar" ? "٠" : "0");
  return (
    <form
      className="space-y-4"
      onSubmit={(e) => {
        e.preventDefault();
        submitted.current = true;
        submit.mutate();
      }}
    >
      <Panel padding="sm" className="sticky top-16 z-10 flex items-center justify-between gap-2">
        <span className="font-medium">
          <bdi dir="auto">{locale === "ar" && attempt.test.titleAr ? attempt.test.titleAr : attempt.test.title}</bdi>
        </span>
        <span role="timer" aria-live="off" className="font-mono">
          {tr("Time left")}: <bdi dir="ltr">{mm}:{ss}</bdi>
        </span>
      </Panel>
      {attempt.questions.map((q, i) => {
        const body = locale === "ar" && q.bodyAr ? q.bodyAr : q.body;
        return (
          <Panel key={q.id} className="space-y-2">
            <fieldset className="space-y-2">
              <legend className="font-medium">
                <bdi>{formatNumber(i + 1)}</bdi>. <bdi dir="auto">{body}</bdi>
              </legend>
              {q.type === "short" ? (
                <Input
                  aria-label={tr(body)}
                  value={(answers[q.id] as string) ?? ""}
                  maxLength={2000}
                  onChange={(e) => setAnswers((a) => ({ ...a, [q.id]: e.target.value }))}
                  onBlur={(e) => set(q.id, e.target.value)}
                />
              ) : (
                q.options.map((o) => {
                  const text = locale === "ar" && o.textAr ? o.textAr : o.text;
                  const current = answers[q.id];
                  const checked = Array.isArray(current) ? current.includes(o.id) : current === o.id;
                  return (
                    <label key={o.id} htmlFor={`${q.id}-${o.id}`} className="flex items-center gap-2 text-sm">
                      <input
                        id={`${q.id}-${o.id}`}
                        aria-label={text}
                        type={q.multiple ? "checkbox" : "radio"}
                        name={q.id}
                        checked={checked}
                        onChange={() => {
                          if (!q.multiple) return set(q.id, o.id);
                          const list = Array.isArray(current) ? current : [];
                          set(q.id, checked ? list.filter((x) => x !== o.id) : [...list, o.id]);
                        }}
                      />
                      <bdi dir="auto">{text}</bdi>
                    </label>
                  );
                })
              )}
            </fieldset>
          </Panel>
        );
      })}
      {submit.error ? (
        <p role="alert" className="text-sm text-destructive">
          {toApiError(submit.error).message}
        </p>
      ) : null}
      <Button type="submit" disabled={submit.isPending}>
        {submit.isPending ? tr("Sending") : tr("Submit answers")}
      </Button>
    </form>
  );
}

function ResultPanel({ result, onBack }: { result: AttemptResult; onBack: () => void }) {
  const { tr, formatNumber } = useI18n();
  const label =
    result.status === "passed" ? "Passed" : result.status === "expired" ? "Time ran out" : "Not passed";
  return (
    <Panel className="space-y-2" role="status">
      <p className="text-lg font-semibold">{tr(label)}</p>
      <p className="text-sm">
        {tr("Your score")}: <bdi>{formatNumber(result.score ?? 0)}%</bdi> · {tr("Pass mark")}:{" "}
        <bdi>{formatNumber(result.passMark)}%</bdi>
      </p>
      <p className="text-sm text-muted-foreground">
        {tr("Only you can see this result. You can take the same test again after 30 days.")}
      </p>
      <Button variant="outline" onClick={onBack}>
        {tr("Back to tests")}
      </Button>
    </Panel>
  );
}

function TestList({ onStart }: { onStart: (a: AttemptView) => void }) {
  const { tr, locale, formatNumber } = useI18n();
  const tests = useQuery({ queryKey: ["trust", "skill-tests"], queryFn: trustService.skillTests });
  const mine = useQuery({ queryKey: ["trust", "attempts"], queryFn: trustService.myAttempts });
  const start = useMutation({ mutationFn: trustService.startTest, onSuccess: onStart });
  return (
    <div className="space-y-6">
      <AsyncState
        query={tests}
        skeleton={<CardSkeleton rows={3} />}
        isEmpty={(p) => p.results.length === 0}
        empty={<EmptyState title={tr("No skill tests yet")} body={tr("Tests appear here when the USAM team publishes them.")} />}
      >
        {(page) => (
          <div className="grid gap-3 md:grid-cols-2">
            {page.results.map((t) => (
              <Panel key={t.id} className="space-y-2">
                <div className="flex flex-wrap items-center gap-2">
                  <p className="font-medium">
                    <bdi dir="auto">{locale === "ar" && t.titleAr ? t.titleAr : t.title}</bdi>
                  </p>
                  {t.isExample ? <Badge variant="outline">{tr("Example")}</Badge> : null}
                </div>
                <p className="text-sm text-muted-foreground">
                  <bdi dir="auto">{t.skill}</bdi> · <bdi>{formatNumber(t.questionCount)}</bdi> {tr("questions")} ·{" "}
                  <bdi>{formatNumber(t.durationMin)}</bdi> {tr("minutes")} · {tr("Pass mark")}{" "}
                  <bdi>{formatNumber(t.passMark)}%</bdi>
                </p>
                <Button size="sm" disabled={start.isPending} onClick={() => start.mutate(t.id)}>
                  {tr("Start test")}
                </Button>
              </Panel>
            ))}
          </div>
        )}
      </AsyncState>
      {start.error ? (
        <p role="alert" className="text-sm text-destructive">
          {toApiError(start.error).message}
        </p>
      ) : null}
      <section className="space-y-2">
        <h2 className="font-semibold">{tr("Your results")}</h2>
        <AsyncState
          query={mine}
          skeleton={<CardSkeleton rows={1} />}
          isEmpty={(p) => p.results.length === 0}
          empty={<p className="text-sm text-muted-foreground">{tr("You have not taken a test yet.")}</p>}
        >
          {(page) => (
            <ul className="space-y-1 text-sm">
              {page.results.map((r) => (
                <li key={r.id}>
                  <bdi dir="auto">{r.test}</bdi> · {tr(r.status === "passed" ? "Passed" : r.status === "in_progress" ? "In progress" : r.status === "expired" ? "Time ran out" : "Not passed")}
                  {r.score !== null ? (
                    <>
                      {" "}
                      · <bdi>{formatNumber(r.score)}%</bdi>
                    </>
                  ) : null}
                </li>
              ))}
            </ul>
          )}
        </AsyncState>
      </section>
    </div>
  );
}

export function SkillTestsPage() {
  const { tr } = useI18n();
  const client = useQueryClient();
  const [attempt, setAttempt] = useState<AttemptView | null>(null);
  const [result, setResult] = useState<AttemptResult | null>(null);
  const back = () => {
    setAttempt(null);
    setResult(null);
    void client.invalidateQueries({ queryKey: ["trust", "attempts"] });
  };
  return (
    <AppShell
      title={tr("Skill tests")}
      description={tr("Timed tests set by the USAM team. A pass adds a Skill-tested badge to your profile.")}
    >
      {IS_MOCK_TRANSPORT ? (
        <EmptyState title={tr("Skill tests need the live service")} body={tr("This page has no demo data.")} />
      ) : result ? (
        <ResultPanel result={result} onBack={back} />
      ) : attempt ? (
        <Taking attempt={attempt} onDone={setResult} />
      ) : (
        <TestList onStart={setAttempt} />
      )}
    </AppShell>
  );
}
