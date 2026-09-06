import { zodResolver } from "@hookform/resolvers/zod";
import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useForm } from "react-hook-form";

import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { AuthShell } from "@/features/auth/auth-shell";
import {
  Field,
  FormError,
  GoogleButton,
  OrDivider,
  PasswordInput,
  SubmitButton,
} from "@/features/auth/form-parts";
import { loginSchema, type LoginValues } from "@/features/auth/schemas";
import { useGoogleSignIn, useLogin, useServerErrors } from "@/hooks/use-auth";
import { useAuthStore } from "@/stores/auth-store";

export const Route = createFileRoute("/login")({
  head: () => ({
    meta: [
      { title: "Sign in — Ovria" },
      { name: "description", content: "Sign in to your Ovria account to manage problems, contracts and outcomes." },
      { property: "og:title", content: "Sign in — Ovria" },
      { property: "og:description", content: "Access your Ovria workspace." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: LoginPage,
});

function LoginPage() {
  const login = useLogin();
  const google = useGoogleSignIn();
  const navigate = useNavigate();
  const { error, fieldErrors, capture, reset } = useServerErrors();
  const wasExpired = useAuthStore((s) => s.status === "expired");

  const form = useForm<LoginValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "", remember: true },
    mode: "onBlur",
  });

  const onSubmit = form.handleSubmit(async (values) => {
    reset();
    try {
      await login.mutateAsync(values);
    } catch (raw) {
      capture(raw);
    }
  });

  return (
    <AuthShell
      title="Welcome back"
      subtitle="Sign in to pick up your problems, contracts and outcomes."
      footer={
        <p>
          New here?{" "}
          <Link to="/register" className="focus-ring font-medium text-primary underline-offset-4 hover:underline">
            Create an account
          </Link>
        </p>
      }
    >
      <div className="space-y-5">
        {wasExpired ? (
          <div role="status" className="rounded-lg border border-border bg-muted/50 p-3 text-sm">
            Your previous session expired for security. Sign in again to continue where you left off.
          </div>
        ) : null}

        <FormError error={error} />

        <form onSubmit={onSubmit} noValidate className="space-y-5">
          <Field label="Email" htmlFor="email" error={form.formState.errors.email?.message ?? fieldErrors?.["email"]?.[0]}>
            <Input
              id="email"
              type="email"
              autoComplete="email"
              placeholder="you@company.com"
              aria-invalid={Boolean(form.formState.errors.email)}
              {...form.register("email")}
            />
          </Field>

          <Field label="Password" htmlFor="password" error={form.formState.errors.password?.message}>
            <PasswordInput id="password" autoComplete="current-password" {...form.register("password")} />
          </Field>

          <div className="flex items-center justify-between gap-4">
            <div className="flex items-center gap-2">
              <Checkbox
                id="remember"
                checked={form.watch("remember")}
                onCheckedChange={(v) => form.setValue("remember", v === true)}
              />
              <Label htmlFor="remember" className="text-sm font-normal">
                Keep me signed in
              </Label>
            </div>
            <Link
              to="/forgot-password"
              className="focus-ring text-sm font-medium text-primary underline-offset-4 hover:underline"
            >
              Forgot password?
            </Link>
          </div>

          <SubmitButton pending={login.isPending}>Sign in</SubmitButton>
        </form>

        <OrDivider />
        <GoogleButton
          pending={google.isPending}
          onClick={() => void navigate({ to: "/oauth/google/callback" })}
        />

        <p className="text-xs text-muted-foreground">
          Demo hints: any email works. Use password <code>wrongpass</code> for invalid credentials,
          an email starting with <code>rate@</code> for the rate-limit state, or{" "}
          <code>new@</code> to land in onboarding.
        </p>
      </div>
    </AuthShell>
  );
}
