import type { FormEvent } from "react";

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
import type { stepUpText } from "@/services/step-up";
import { useTr } from "@/i18n/provider";

/** The re-enter-password dialog itself; state and the prompt live in step-up-dialog.tsx. */
export function StepUpForm({
  text,
  password,
  onPassword,
  error,
  busy,
  onSubmit,
  onClose,
}: {
  text: (typeof stepUpText)[keyof typeof stepUpText];
  password: string;
  onPassword: (value: string) => void;
  error: string | null;
  busy: boolean;
  onSubmit: (event: FormEvent) => void;
  onClose: (token: string | null) => void;
}) {
  const tr = useTr();
  return (
    <Dialog open onOpenChange={(next) => (next ? undefined : onClose(null))}>
      <DialogContent>
        <form onSubmit={onSubmit} className="space-y-4">
          <DialogHeader>
            <DialogTitle>{tr(text.title)}</DialogTitle>
            <DialogDescription>{tr(text.description)}</DialogDescription>
          </DialogHeader>
          <div className="space-y-2">
            <label htmlFor="step-up-password" className="text-sm font-medium">
              {text.password}
            </label>
            <Input
              id="step-up-password"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => onPassword(event.target.value)}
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
            <Button type="button" variant="outline" onClick={() => onClose(null)}>
              {text.cancel}
            </Button>
            <Button type="submit" disabled={busy || !password}>
              {busy ? text.checking : text.confirm}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
