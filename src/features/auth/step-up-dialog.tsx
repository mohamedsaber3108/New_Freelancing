import { useEffect, useRef, useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { useI18n } from "@/i18n/provider";
import { isApiError } from "@/services/api-client";
import { registerStepUpPrompt, stepUpText, type StepUpPrompt } from "@/services/step-up";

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

  return (
    <Dialog open={open !== null} onOpenChange={(next) => (next ? undefined : close(null))}>
      <DialogContent>
        <form onSubmit={onSubmit} className="space-y-4">
          <DialogHeader>
            <DialogTitle>{t.title}</DialogTitle>
            <DialogDescription>{t.description}</DialogDescription>
          </DialogHeader>
          <div className="space-y-2">
            <label htmlFor="step-up-password" className="text-sm font-medium">
              {t.password}
            </label>
            <Input
              id="step-up-password"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              aria-invalid={error ? true : undefined}
              aria-describedby={error ? "step-up-error" : undefined}
            />
            {error ? (
              <p id="step-up-error" role="alert" className="text-sm text-destructive">
                {error}
              </p>
            ) : null}
          </div>
          <DialogFooter className="gap-2">
            <Button type="button" variant="outline" onClick={() => close(null)}>
              {t.cancel}
            </Button>
            <Button type="submit" disabled={busy || !password}>
              {busy ? t.checking : t.confirm}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
