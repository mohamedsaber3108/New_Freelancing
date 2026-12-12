import { createFileRoute, Link } from "@tanstack/react-router";
import { useState } from "react";

import { meta } from "@/components/marketing/page-kit";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { AuthShell } from "@/features/auth/auth-shell";
import { Field, FormError, PasswordInput, SubmitButton } from "@/features/auth/form-parts";
import { useI18n } from "@/i18n/provider";
import { toApiError } from "@/services/api-client";
import {
  groupSecret,
  staffMfaService,
  type MfaCredentials,
  type MfaEnrolStart,
} from "@/services/staff-mfa";
import type { ApiError } from "@/types";

export const Route = createFileRoute("/admin-mfa")({
  head: () =>
    meta(
      "Staff two-step verification — USAM",
      "Set up two-step verification for a staff account.",
      {
        noindex: true,
      },
    ),
  component: StaffMfaPage,
});

type Step = "credentials" | "scan" | "done";

function StaffMfaPage() {
  const { tr } = useI18n();
  const [step, setStep] = useState<Step>("credentials");
  const [creds, setCreds] = useState<MfaCredentials>({ email: "", password: "", enrolCode: "" });
  const [setup, setSetup] = useState<MfaEnrolStart | null>(null);
  const [code, setCode] = useState("");
  const [recovery, setRecovery] = useState<string[]>([]);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [copied, setCopied] = useState(false);

  async function begin(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    setPending(true);
    try {
      setSetup(await staffMfaService.start(creds));
      setStep("scan");
    } catch (raw) {
      setError(toApiError(raw));
    } finally {
      setPending(false);
    }
  }

  async function confirm(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    setPending(true);
    try {
      const result = await staffMfaService.confirm({ ...creds, code: code.trim() });
      setRecovery(result.recoveryCodes);
      // Do not keep the password or the one-time code in memory after use.
      setCreds({ email: creds.email, password: "", enrolCode: "" });
      setCode("");
      setStep("done");
    } catch (raw) {
      setError(toApiError(raw));
    } finally {
      setPending(false);
    }
  }

  async function copyCodes() {
    try {
      await navigator.clipboard.writeText(recovery.join("\n"));
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }

  return (
    <AuthShell
      title={tr("Two-step verification")}
      subtitle={tr("Staff accounts must set this up before they can sign in to the admin console.")}
      footer={
        <p>
          <Link
            to="/login"
            className="focus-ring font-medium text-primary underline-offset-4 hover:underline"
          >
            {tr("Back to sign in")}
          </Link>
        </p>
      }
    >
      <div className="space-y-5">
        <FormError error={error} />

        {step === "credentials" ? (
          <form onSubmit={begin} noValidate className="space-y-5">
            <Field label={tr("Email")} htmlFor="mfa-email">
              <Input
                id="mfa-email"
                type="email"
                autoComplete="email"
                required
                value={creds.email}
                onChange={(e) => setCreds({ ...creds, email: e.target.value })}
              />
            </Field>
            <Field label={tr("Password")} htmlFor="mfa-password">
              <PasswordInput
                id="mfa-password"
                autoComplete="current-password"
                required
                value={creds.password}
                onChange={(e) => setCreds({ ...creds, password: e.target.value })}
              />
            </Field>
            <Field
              label={tr("Setup code")}
              htmlFor="mfa-enrol"
              hint={tr("A one-time code from a superuser. It expires and works once.")}
            >
              <Input
                id="mfa-enrol"
                autoComplete="off"
                required
                value={creds.enrolCode}
                onChange={(e) => setCreds({ ...creds, enrolCode: e.target.value })}
              />
            </Field>
            <SubmitButton pending={pending}>{tr("Continue")}</SubmitButton>
          </form>
        ) : null}

        {step === "scan" && setup ? (
          <form onSubmit={confirm} noValidate className="space-y-5">
            <p className="text-sm">
              {tr("In your authenticator app, add a new account and enter this key by hand.")}
            </p>
            <div className="rounded-lg border border-border bg-muted/50 p-4">
              <p className="text-xs text-muted-foreground">{tr("Secret key")}</p>
              <p
                className="mt-1 select-all break-all font-mono text-lg tracking-wider"
                dir="ltr"
                data-testid="mfa-secret"
              >
                {groupSecret(setup.secret)}
              </p>
            </div>
            <details className="text-sm">
              <summary className="focus-ring cursor-pointer">{tr("Show the setup link")}</summary>
              <p className="mt-2 break-all font-mono text-xs" dir="ltr">
                {setup.otpauthUri}
              </p>
            </details>
            <Field
              label={tr("6-digit code from the app")}
              htmlFor="mfa-code"
              hint={tr("Enter the current code to finish.")}
            >
              <Input
                id="mfa-code"
                inputMode="numeric"
                autoComplete="one-time-code"
                pattern="[0-9]{6}"
                maxLength={6}
                required
                dir="ltr"
                value={code}
                onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))}
              />
            </Field>
            <SubmitButton pending={pending}>{tr("Turn on two-step verification")}</SubmitButton>
          </form>
        ) : null}

        {step === "done" ? (
          <div className="space-y-4" role="status">
            <p className="text-sm font-medium">{tr("Two-step verification is on.")}</p>
            <p className="text-sm">
              {tr("Save these recovery codes now. Each works once. They are not shown again.")}
            </p>
            <ul
              className="grid grid-cols-2 gap-2 rounded-lg border border-border bg-muted/50 p-4 font-mono text-sm"
              dir="ltr"
              data-testid="mfa-recovery"
            >
              {recovery.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
            <div className="flex flex-wrap items-center gap-3">
              <Button type="button" variant="outline" onClick={() => void copyCodes()}>
                {tr("Copy codes")}
              </Button>
              {copied ? (
                <span className="text-sm text-muted-foreground">{tr("Copied")}</span>
              ) : null}
              <Button asChild>
                <Link to="/login">{tr("Go to sign in")}</Link>
              </Button>
            </div>
          </div>
        ) : null}
      </div>
    </AuthShell>
  );
}
