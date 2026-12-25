import { zodResolver } from "@hookform/resolvers/zod";
import { createFileRoute } from "@tanstack/react-router";
import { KeyRound, Laptop, LogOut, ShieldCheck } from "lucide-react";
import { useForm } from "react-hook-form";

import { AsyncState, CardSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { Switch } from "@/components/ui/switch";
import { Panel, Text } from "@/design-system/primitives";
import { Field, FormError, FormSuccess, PasswordInput, SubmitButton } from "@/features/auth/form-parts";
import { changePasswordSchema, type ChangePasswordValues } from "@/features/auth/schemas";
import { AppShell } from "@/layouts/app-shell";
import {
  useChangePassword,
  useRevokeSession,
  useSecurityOverview,
  useServerErrors,
  useSignOutAllDevices,
} from "@/hooks/use-auth";
import { useI18n, useTr } from "@/i18n/provider";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/security")({
  head: () => ({
    meta: [
      { title: headText("Security center — USAM") },
      { name: "description", content: headText("Manage your password, active sessions, devices, login history, connected accounts and API keys.") },
      { property: "og:title", content: headText("Security center — USAM") },
      { property: "og:description", content: headText("Password, sessions, devices and login history in one place.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: SecurityPage,
});

function ChangePasswordCard() {
  const tr = useTr();
  const changePassword = useChangePassword();
  const { error, capture, reset } = useServerErrors();
  const form = useForm<ChangePasswordValues>({
    resolver: zodResolver(changePasswordSchema),
    defaultValues: { currentPassword: "", password: "", confirmPassword: "" },
    mode: "onBlur",
  });

  const onSubmit = form.handleSubmit(async (values) => {
    reset();
    try {
      await changePassword.mutateAsync({
        currentPassword: values.currentPassword,
        password: values.password,
      });
      form.reset();
    } catch (raw) {
      capture(raw);
    }
  });

  return (
    <Panel className="space-y-5">
      <div className="flex items-start gap-3">
        <KeyRound className="mt-0.5 size-5 text-primary" aria-hidden />
        <div>
          <h2 className="font-semibold">{tr("Password")}</h2>
          <p className="text-sm text-muted-foreground">{tr("Changing it signs out every other device.")}</p>
        </div>
      </div>

      <FormError error={error} />
      {changePassword.isSuccess && !error ? <FormSuccess title={tr("Password updated")} /> : null}

      <form onSubmit={onSubmit} noValidate className="space-y-4 max-w-md">
        <Field label={tr("Current password")} htmlFor="currentPassword" error={form.formState.errors.currentPassword?.message}>
          <PasswordInput id="currentPassword" autoComplete="current-password" {...form.register("currentPassword")} />
        </Field>
        <Field label={tr("New password")} htmlFor="newPassword" error={form.formState.errors.password?.message}>
          <PasswordInput id="newPassword" autoComplete="new-password" {...form.register("password")} />
        </Field>
        <Field label={tr("Confirm new password")} htmlFor="confirmNewPassword" error={form.formState.errors.confirmPassword?.message}>
          <PasswordInput id="confirmNewPassword" autoComplete="new-password" {...form.register("confirmPassword")} />
        </Field>
        <SubmitButton pending={changePassword.isPending} className="sm:w-auto">
          {tr("Update password")}
        </SubmitButton>
      </form>
      <p className="text-xs text-muted-foreground">{tr("Demo hint: current password")}{" "}<code>wrongpass</code>{" "}{tr("returns a field error.")}</p>
    </Panel>
  );
}

/** The server sends a time stamp; the demo data also sends phrases such as "2 hours ago". */
function useWhen() {
  const { tr, formatDate } = useI18n();
  return (value: string) => (/^\d{4}-\d{2}-\d{2}/.test(value) ? formatDate(value) : tr(value));
}

function SecurityPage() {
  const tr = useTr();
  const when = useWhen();
  const query = useSecurityOverview();
  const revoke = useRevokeSession();
  const signOutAll = useSignOutAllDevices();

  return (
    <AppShell title={tr("Security center")} description={tr("Everything protecting your account, in one place.")}>
      <div className="space-y-6">
        <ChangePasswordCard />

        <AsyncState query={query} skeleton={<CardSkeleton rows={6} />}>
          {(data) => (
            <div className="space-y-6">
              <Panel className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div className="flex items-start gap-3">
                    <ShieldCheck className="mt-0.5 size-5 text-primary" aria-hidden />
                    <div>
                      <h2 className="font-semibold">{tr("Two-factor authentication")}</h2>
                      <p className="text-sm text-muted-foreground">
                        {data.twoFactorEnabled ? tr("Enabled with an authenticator app.") : tr("Add a second step when signing in.")}
                      </p>
                    </div>
                  </div>
                  <Switch checked={data.twoFactorEnabled} aria-label={tr("Two-factor authentication")} disabled />
                </div>
                <Text token="caption">{tr("Available once your account connects to the live service.")}</Text>
              </Panel>

              <Panel className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-start gap-3">
                    <Laptop className="mt-0.5 size-5 text-primary" aria-hidden />
                    <div>
                      <h2 className="font-semibold">{tr("Active sessions and devices")}</h2>
                      <p className="text-sm text-muted-foreground">{tr("Sign out anything you don't recognise.")}</p>
                    </div>
                  </div>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => signOutAll.mutate(undefined)}
                    disabled={signOutAll.isPending}
                  >
                    <LogOut className="size-4" aria-hidden />
                    {tr("Sign out all devices")}
                  </Button>
                </div>
                <Separator />
                <ul className="divide-y divide-border">
                  {data.sessions.map((session) => (
                    <li key={session.id} className="flex flex-wrap items-center gap-3 py-3">
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <p className="font-medium">
                            {session.device} · {session.browser}
                          </p>
                          {session.current ? <Badge>{tr("This device")}</Badge> : null}
                        </div>
                        <p className="text-sm text-muted-foreground">
                          {session.location} · {session.ip}{" · "}{tr("active")}{" "}{when(session.lastActive)}
                        </p>
                      </div>
                      {!session.current ? (
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => revoke.mutate({ id: session.id })}
                          disabled={revoke.isPending}
                        >
                          {tr("Sign out")}
                        </Button>
                      ) : null}
                    </li>
                  ))}
                </ul>
              </Panel>

              <div className="grid gap-6 lg:grid-cols-2">
                <Panel className="space-y-3">
                  <h2 className="font-semibold">{tr("Login history")}</h2>
                  <ul className="divide-y divide-border">
                    {data.loginHistory.map((event) => (
                      <li key={event.id} className="flex items-center justify-between gap-3 py-2.5 text-sm">
                        <span className="min-w-0">
                          <span className="block font-medium">{when(event.at)}</span>
                          <span className="text-muted-foreground">
                            {event.location} · {event.device}
                          </span>
                        </span>
                        <Badge variant={event.result === "success" ? "secondary" : "destructive"}>{tr(event.result)}</Badge>
                      </li>
                    ))}
                  </ul>
                </Panel>

                <div className="space-y-6">
                  <Panel className="space-y-3">
                    <h2 className="font-semibold">{tr("Connected accounts")}</h2>
                    <ul className="divide-y divide-border">
                      {data.connectedAccounts.map((account) => (
                        <li key={account.id} className="flex items-center justify-between gap-3 py-2.5 text-sm">
                          <span className="min-w-0">
                            <span className="block font-medium">{tr(account.label)}</span>
                            <span className="text-muted-foreground">{account.email ?? tr("Not connected")}</span>
                          </span>
                          <Button variant="ghost" size="sm">
                            {account.connected ? tr("Disconnect") : tr("Connect")}
                          </Button>
                        </li>
                      ))}
                    </ul>
                  </Panel>

                  <Panel className="space-y-3">
                    <h2 className="font-semibold">{tr("API keys")}</h2>
                    {data.apiKeys.length === 0 ? (
                      <p className="text-sm text-muted-foreground">{tr("No keys yet. Available with the live service.")}</p>
                    ) : (
                      <ul className="divide-y divide-border">
                        {data.apiKeys.map((key) => (
                          <li key={key.id} className="flex items-center justify-between gap-3 py-2.5 text-sm">
                            <span className="min-w-0">
                              <span className="block font-medium">{tr(key.label)}</span>
                              <span className="font-mono text-muted-foreground">{key.masked}</span>
                            </span>
                            <span className="text-muted-foreground">{(key.lastUsed && when(key.lastUsed)) ?? tr("Never used")}</span>
                          </li>
                        ))}
                      </ul>
                    )}
                  </Panel>
                </div>
              </div>

              <Text token="caption">{tr("Password last changed")}{" "}{when(data.passwordUpdatedAt)}.</Text>
            </div>
          )}
        </AsyncState>
      </div>
    </AppShell>
  );
}
