import { AlertTriangle, Check, Eye, EyeOff, Loader2 } from "lucide-react";
import { useState, type ReactNode } from "react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { passwordStrength } from "@/features/auth/schemas";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";
import type { ApiError } from "@/types";
import { useTr } from "@/i18n/provider";

export function Field({
  label,
  htmlFor,
  error,
  hint,
  children,
}: {
  label: string;
  htmlFor: string;
  error?: string | undefined;
  hint?: string;
  children: ReactNode;
}) {
  const tr = useTr();
  return (
    <div className="space-y-2">
      <Label htmlFor={htmlFor}>{tr(label)}</Label>
      {children}
      {hint && !error ? <p className="text-xs text-muted-foreground">{tr(hint)}</p> : null}
      {error ? (
        <p id={`${htmlFor}-error`} role="alert" className="text-xs font-medium text-destructive">
          {error}
        </p>
      ) : null}
    </div>
  );
}

export function PasswordInput({
  id,
  error,
  ...props
}: React.ComponentProps<typeof Input> & { id: string; error?: string | undefined }) {
  const tr = useTr();
  const [visible, setVisible] = useState(false);
  return (
    <div className="relative">
      <Input
        id={id}
        type={visible ? "text" : "password"}
        aria-invalid={Boolean(error)}
        aria-describedby={error ? `${id}-error` : undefined}
        className="pe-11"
        {...props}
      />
      <Button
        type="button"
        variant="ghost"
        size="icon"
        onClick={() => setVisible((v) => !v)}
        aria-label={visible ? tr("Hide password") : tr("Show password")}
        title={visible ? tr("Hide password") : tr("Show password")}
        aria-pressed={visible}
        className="absolute end-1 top-1/2 size-8 -translate-y-1/2"
      >
        {visible ? <EyeOff className="size-4" aria-hidden /> : <Eye className="size-4" aria-hidden />}
      </Button>
    </div>
  );
}

export function PasswordMeter({ value }: { value: string }) {
  const { tr } = useI18n();
  const { score, label } = passwordStrength(value);
  return (
    <div className="space-y-1.5" aria-live="polite">
      <div className="flex gap-1.5">
        {[0, 1, 2, 3].map((i) => (
          <span
            key={i}
            className={cn(
              "h-1.5 flex-1 rounded-full bg-muted transition-colors",
              i < score && (score <= 1 ? "bg-destructive" : score === 2 ? "bg-amber-500" : "bg-primary"),
            )}
          />
        ))}
      </div>
      <p className="text-xs text-muted-foreground">{tr("Password strength")}: {tr(label)}</p>
    </div>
  );
}

/** Non-field server errors (rate limits, bad credentials, outages). */
export function FormError({ error }: { error: ApiError | null }) {
  const { tr } = useI18n();
  if (!error) return null;
  const title =
    error.code === "rate_limit"
      ? tr("Too many attempts")
      : error.code === "unauthorized"
        ? tr("We couldn't sign you in")
        : error.code === "offline"
          ? tr("You appear to be offline")
          : error.code === "conflict"
            ? tr("Account already exists")
            : tr("Something went wrong");
  return (
    <Alert variant="destructive" role="alert">
      <AlertTriangle className="size-4" aria-hidden />
      <AlertTitle>{tr(title)}</AlertTitle>
      <AlertDescription>{error.message}</AlertDescription>
    </Alert>
  );
}

export function FormSuccess({ title, body }: { title: string; body?: string }) {
  const tr = useTr();
  return (
    <Alert role="status" className="border-primary/30 bg-primary/5">
      <Check className="size-4 text-primary" aria-hidden />
      <AlertTitle>{tr(title)}</AlertTitle>
      {body ? <AlertDescription>{tr(body)}</AlertDescription> : null}
    </Alert>
  );
}

export function SubmitButton({
  pending,
  children,
  className,
}: {
  pending: boolean;
  children: ReactNode;
  className?: string;
}) {
  return (
    <Button type="submit" size="lg" disabled={pending} className={cn("w-full", className)}>
      {pending ? <Loader2 className="size-4 animate-spin" aria-hidden /> : null}
      {children}
    </Button>
  );
}

export function GoogleButton({
  onClick,
  pending,
  label = "Continue with Google",
}: {
  onClick: () => void;
  pending?: boolean;
  label?: string;
}) {
  const { tr } = useI18n();
  return (
    <Button type="button" variant="outline" size="lg" className="w-full" onClick={onClick} disabled={pending}>
      {pending ? (
        <Loader2 className="size-4 animate-spin" aria-hidden />
      ) : (
        <svg viewBox="0 0 24 24" className="size-4" aria-hidden focusable="false">
          <path fill="#EA4335" d="M12 10.2v3.9h5.5a4.7 4.7 0 0 1-2 3.1l3.2 2.5c1.9-1.7 3-4.3 3-7.3 0-.7-.1-1.4-.2-2z" />
          <path fill="#34A853" d="M12 22c2.7 0 5-.9 6.7-2.3l-3.2-2.5c-.9.6-2 1-3.5 1a6 6 0 0 1-5.7-4.1l-3.3 2.5A10 10 0 0 0 12 22z" />
          <path fill="#FBBC05" d="M6.3 14.1a6 6 0 0 1 0-3.8L3 7.8a10 10 0 0 0 0 8.8z" />
          <path fill="#4285F4" d="M12 5.9c1.5 0 2.8.5 3.8 1.5l2.8-2.8A10 10 0 0 0 3 7.8l3.3 2.5A6 6 0 0 1 12 5.9z" />
        </svg>
      )}
      {tr(label)}
    </Button>
  );
}

export function OrDivider() {
  const { tr } = useI18n();
  return (
    <div className="flex items-center gap-3 text-xs uppercase tracking-[0.12em] text-muted-foreground">
      <span className="h-px flex-1 bg-border" />
      {tr("or")}
      <span className="h-px flex-1 bg-border" />
    </div>
  );
}
