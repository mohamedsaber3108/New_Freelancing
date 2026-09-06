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

type Search = { token?: string | undefined };

export const Route = createFileRoute("/reset-password")({
  validateSearch: (search: Record<string, unknown>): Search => ({
    token: typeof search["token"] === "string" ? search["token"] : undefined,
  }),
  head: () => ({
    meta: [
      { title: "Choose a new password — Ovria" },
      { name: "description", content: "Set a new password for your Ovria account." },
      { property: "og:title", content: "Choose a new password — Ovria" },
      { property: "og:description", content: "Set a new password and sign back in." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: ResetPasswordPage,
});

function ResetPasswordPage() {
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
      <AuthShell title="This link isn't valid" subtitle="The reset link is missing or incomplete.">
        <Button asChild size="lg">
          <Link to="/forgot-password">Request a new link</Link>
        </Button>
      </AuthShell>
    );
  }

  if (resetPassword.isSuccess) {
    return (
      <AuthShell title="Password updated" subtitle="You can sign in with your new password now.">
        <div className="space-y-5">
          <FormSuccess title="All set" body="For safety, we signed out every other device." />
          <Button size="lg" className="w-full" onClick={() => void navigate({ to: "/login" })}>
            Go to sign in
          </Button>
        </div>
      </AuthShell>
    );
  }

  return (
    <AuthShell title="Choose a new password" subtitle="Use at least 10 characters with a mix of cases and numbers.">
      <div className="space-y-5">
        <FormError error={error} />
        {error ? (
          <Button asChild variant="outline">
            <Link to="/forgot-password">Request a new link</Link>
          </Button>
        ) : null}
        <form onSubmit={onSubmit} noValidate className="space-y-5">
          <Field label="New password" htmlFor="password" error={form.formState.errors.password?.message}>
            <PasswordInput id="password" autoComplete="new-password" {...form.register("password")} />
          </Field>
          <PasswordMeter value={form.watch("password")} />
          <Field
            label="Confirm password"
            htmlFor="confirmPassword"
            error={form.formState.errors.confirmPassword?.message}
          >
            <PasswordInput id="confirmPassword" autoComplete="new-password" {...form.register("confirmPassword")} />
          </Field>
          <SubmitButton pending={resetPassword.isPending}>Update password</SubmitButton>
        </form>
        <p className="text-xs text-muted-foreground">
          Demo hint: open this page with <code>?token=expired</code> to see the expired-link state.
        </p>
      </div>
    </AuthShell>
  );
}
