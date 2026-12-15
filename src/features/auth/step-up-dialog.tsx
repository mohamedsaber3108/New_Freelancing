import { Suspense, lazy, useEffect, useRef, useState, type FormEvent } from "react";

import { useI18n } from "@/i18n/provider";
import { isApiError } from "@/services/api-client";
import { registerStepUpPrompt, stepUpText, type StepUpPrompt } from "@/services/step-up";

// The dialog loads when a step-up is first asked for, not with every page (spec 14 task 7).
const StepUpForm = lazy(() =>
  import("./step-up-form").then((mod) => ({ default: mod.StepUpForm })),
);

type Open = { submit: (password: string) => Promise<string>; done: (token: string | null) => void };

/**
 * Re-enter-password dialog for money actions (403 STEP_UP_REQUIRED). The HTTP transport asks it
 * for a token, then retries the request once. Mounted once in the root route.
 */
export function StepUpDialog() {
  const { locale } = useI18n();
  const t = stepUpText[locale === "ar" ? "ar" : "en"];
  const [open, setOpen] = useState<Open | null>(null);
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const current = useRef<Open | null>(null);
  current.current = open;

  useEffect(() => {
    const prompt: StepUpPrompt = (submit) =>
      new Promise((resolve) => {
        setPassword("");
        setError(null);
        setOpen({ submit, done: resolve });
      });
    registerStepUpPrompt(prompt);
    return () => {
      registerStepUpPrompt(null);
      current.current?.done(null);
    };
  }, []);

  const close = (token: string | null) => {
    open?.done(token);
    setOpen(null);
    setPassword("");
  };

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    if (!open || !password) return;
    setBusy(true);
    setError(null);
    try {
      close(await open.submit(password));
    } catch (err) {
      // Wrong password (400) or lockout (429): the transport already wrote a bilingual message.
      if (!isApiError(err)) setError(t.required);
      else setError(err.status === 400 ? t.wrong : err.message);
    } finally {
      setBusy(false);
    }
  };

  if (!open) return null;
  return (
    <Suspense fallback={null}>
      <StepUpForm
        text={t}
        password={password}
        onPassword={setPassword}
        error={error}
        busy={busy}
        onSubmit={onSubmit}
        onClose={close}
      />
    </Suspense>
  );
}
