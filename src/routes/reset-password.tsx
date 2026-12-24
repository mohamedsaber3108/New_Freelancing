import { zodResolver } from "@hookform/resolvers/zod";
import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useForm } from "react-hook-form";

import { Button } from "@/components/ui/button";
import { AuthShell } from "@/features/auth/auth-shell";
import {
  Field,
  FormError,
  FormSuccess,
  PasswordInput,
  PasswordMeter,
  SubmitButton,
} from "@/features/auth/form-parts";
import { resetPasswordSchema, type ResetPasswordValues } from "@/features/auth/schemas";
import { useResetPassword, useServerErrors } from "@/hooks/use-auth";
import { useTr } from "@/i18n/provider";
import { headText } from "@/i18n/locale";

type Search = { token?: string | undefined };

export const Route = createFileRoute("/reset-password")({
  validateSearch: (search: Record<string, unknown>): Search => ({
    token: typeof search["token"] === "string" ? search["token"] : undefined,
  }),
  head: () => ({
    meta: [
      { title: headText("Choose a new password — USAM") },
      { name: "description", content: headText("Set a new password for your USAM account.") },
      { property: "og:title", content: headText("Choose a new password — USAM") },
      { property: "og:description", content: headText("Set a new password and sign back in.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: ResetPasswordPage,
});

function ResetPasswordPage() {
  const tr = useTr();
  const { token } = Route.useSearch();
  const navigate = useNavigate();
  const resetPassword = useResetPassword();
  const { error, capture, reset } = useServerErrors();

  const form = useForm<ResetPasswordValues>({
    resolver: zodResolver(resetPasswordSchema),
    defaultValues: { password: "", confirmPassword: "" },
    mode: "onBlur",
  });

  const onSubmit = form.handleSubmit(async (values) => {
    reset();
    try {
      await resetPassword.mutateAsync({ token: token ?? "demo", password: values.password });
    } catch (raw) {
      capture(raw);
    }
  });

  if (!token) {
    return (
      <AuthShell title={tr("This link isn't valid")} subtitle={tr("The reset link is missing or incomplete.")}>
        <Button asChild size="lg">
          <Link to="/forgot-password">{tr("Request a new link")}</Link>
        </Button>
      </AuthShell>
    );
  }

  if (resetPassword.isSuccess) {
    return (
      <AuthShell title={tr("Password updated")} subtitle={tr("You can sign in with your new password now.")}>
        <div className="space-y-5">
          <FormSuccess title={tr("All set")} body={tr("For safety, we signed out every other device.")} />
          <Button size="lg" className="w-full" onClick={() => void navigate({ to: "/login" })}>
            {tr("Go to sign in")}
          </Button>
        </div>
      </AuthShell>
    );
  }

  return (
    <AuthShell title={tr("Choose a new password")} subtitle={tr("Use at least 10 characters with a mix of cases and numbers.")}>
      <div className="space-y-5">
        <FormError error={error} />
        {error ? (
          <Button asChild variant="outline">
            <Link to="/forgot-password">{tr("Request a new link")}</Link>
          </Button>
        ) : null}
        <form onSubmit={onSubmit} noValidate className="space-y-5">
          <Field label={tr("New password")} htmlFor="password" error={form.formState.errors.password?.message}>
            <PasswordInput id="password" autoComplete="new-password" {...form.register("password")} />
          </Field>
          <PasswordMeter value={form.watch("password")} />
          <Field
            label={tr("Confirm password")}
            htmlFor="confirmPassword"
            error={form.formState.errors.confirmPassword?.message}
          >
            <PasswordInput id="confirmPassword" autoComplete="new-password" {...form.register("confirmPassword")} />
          </Field>
          <SubmitButton pending={resetPassword.isPending}>{tr("Update password")}</SubmitButton>
        </form>
        <p className="text-xs text-muted-foreground">
          {tr("Demo hint: open this page with")}{" "}<code>?token=expired</code>{" "}{tr("to see the expired-link state.")}
        </p>
      </div>
    </AuthShell>
  );
}
