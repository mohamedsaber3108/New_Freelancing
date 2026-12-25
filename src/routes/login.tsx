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
import { sanitizeRedirect } from "@/lib/safe-redirect";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import { mfaErrorCode } from "@/services/staff-mfa";
import { useI18n } from "@/i18n/provider";
import { useGoogleSignIn, useLogin, useServerErrors } from "@/hooks/use-auth";
import { useAuthStore } from "@/stores/auth-store";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/login")({
  head: () => ({
    meta: [
      { title: headText("Sign in — USAM") },
      { name: "description", content: headText("Sign in to your USAM account to manage problems, contracts and outcomes.") },
      { property: "og:title", content: headText("Sign in — USAM") },
      { property: "og:description", content: headText("Access your USAM workspace.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: LoginPage,
});

function LoginPage() {
  const { tr } = useI18n();
  const login = useLogin();
  const google = useGoogleSignIn();
  const navigate = useNavigate();
  const { error, fieldErrors, capture, reset } = useServerErrors();
  const wasExpired = useAuthStore((s) => s.status === "expired");
  // Carry a validated return-URL (Master Ecosystem deep links) across to register.
  const redirect = sanitizeRedirect(
    typeof window !== "undefined" ? new URLSearchParams(window.location.search).get("redirect") : null,
  );
  const registerSearch = redirect ? { redirect } : {};

  const form = useForm<LoginValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "", remember: true, otp: "" },
    mode: "onBlur",
  });

  const mfaCode = mfaErrorCode(fieldErrors);
  const askOtp = mfaCode === "mfa_required" || mfaCode === "mfa_invalid";
  const needsEnrolment = mfaCode === "mfa_enrolment_required";

  const onSubmit = form.handleSubmit(async (values) => {
    const { otp, ...rest } = values;
    const keepOtp = askOtp && otp ? { otp } : {};
    reset();
    try {
      await login.mutateAsync({ ...rest, ...keepOtp });
    } catch (raw) {
      capture(raw);
    }
  });

  return (
    <AuthShell
      title={tr("Welcome back")}
      subtitle={tr("Sign in to pick up your problems, contracts and outcomes.")}
      footer={
        <p>
          {tr("New here?")}{" "}
          <Link
            to="/register"
            search={registerSearch}
            className="focus-ring font-medium text-primary underline-offset-4 hover:underline"
          >
            {tr("Create an account")}
          </Link>
        </p>
      }
    >
      <div className="space-y-5">
        {wasExpired ? (
          <div role="status" className="rounded-lg border border-border bg-muted/50 p-3 text-sm">
            {tr("Your previous session expired for security. Sign in again to continue where you left off.")}
          </div>
        ) : null}

        <FormError error={error} />

        <form onSubmit={onSubmit} noValidate className="space-y-5">
          <Field label={tr("Email")} htmlFor="email" error={form.formState.errors.email?.message ?? fieldErrors?.["email"]?.[0]}>
            <Input
              id="email"
              type="email"
              autoComplete="email"
              placeholder={tr("you@company.com")}
              aria-invalid={Boolean(form.formState.errors.email)}
              {...form.register("email")}
            />
          </Field>

          <Field label={tr("Password")} htmlFor="password" error={form.formState.errors.password?.message}>
            <PasswordInput id="password" autoComplete="current-password" {...form.register("password")} />
          </Field>

          {askOtp ? (
            <Field
              label={tr("Verification code")}
              htmlFor="otp"
              hint={tr("The 6-digit code from your authenticator app, or a recovery code.")}
            >
              <Input
                id="otp"
                autoComplete="one-time-code"
                inputMode="text"
                dir="ltr"
                autoFocus
                {...form.register("otp")}
              />
            </Field>
          ) : null}

          {needsEnrolment ? (
            <p className="text-sm" role="status">
              {tr("Staff accounts must set up two-step verification first.")}{" "}
              <Link
                to="/admin-mfa"
                className="focus-ring font-medium text-primary underline-offset-4 hover:underline"
              >
                {tr("Set it up")}
              </Link>
            </p>
          ) : null}

          <div className="flex items-center justify-between gap-4">
            <div className="flex items-center gap-2">
              <Checkbox
                id="remember"
                checked={form.watch("remember")}
                onCheckedChange={(v) => form.setValue("remember", v === true)}
              />
              <Label htmlFor="remember" className="text-sm font-normal">
                {tr("Keep me signed in")}
              </Label>
            </div>
            <Link
              to="/forgot-password"
              className="focus-ring text-sm font-medium text-primary underline-offset-4 hover:underline"
            >
              {tr("Forgot password?")}
            </Link>
          </div>

          <SubmitButton pending={login.isPending}>{tr("Sign in")}</SubmitButton>
        </form>

        <OrDivider />
        <GoogleButton
          pending={google.isPending}
          onClick={() => void navigate({ to: "/oauth/google/callback" })}
        />

        {IS_MOCK_TRANSPORT ? (
          <p className="text-xs text-muted-foreground">
          {tr("Demo hints: any email works. Use password")} <code>wrongpass</code>{" "}
          {tr("for invalid credentials, an email starting with")} <code>rate@</code>{" "}
          {tr("for the rate-limit state, or")} <code>new@</code> {tr("to land in onboarding.")}
        </p>
        ) : null}
      </div>
    </AuthShell>
  );
}
