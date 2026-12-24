import { zodResolver } from "@hookform/resolvers/zod";
import { createFileRoute, Link } from "@tanstack/react-router";
import { useForm } from "react-hook-form";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { AuthShell } from "@/features/auth/auth-shell";
import { Field, FormError, FormSuccess, SubmitButton } from "@/features/auth/form-parts";
import { forgotPasswordSchema, type ForgotPasswordValues } from "@/features/auth/schemas";
import { useForgotPassword, useServerErrors } from "@/hooks/use-auth";
import { useTr } from "@/i18n/provider";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/forgot-password")({
  head: () => ({
    meta: [
      { title: headText("Reset your password — USAM") },
      { name: "description", content: headText("Request a secure password reset link for your USAM account.") },
      { property: "og:title", content: headText("Reset your password — USAM") },
      { property: "og:description", content: headText("Request a password reset link.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: ForgotPasswordPage,
});

function ForgotPasswordPage() {
  const tr = useTr();
  const forgot = useForgotPassword();
  const { error, capture, reset } = useServerErrors();
  const form = useForm<ForgotPasswordValues>({
    resolver: zodResolver(forgotPasswordSchema),
    defaultValues: { email: "" },
    mode: "onBlur",
  });

  const onSubmit = form.handleSubmit(async (values) => {
    reset();
    try {
      await forgot.mutateAsync(values);
    } catch (raw) {
      capture(raw);
    }
  });

  const sentTo = forgot.data?.email;

  return (
    <AuthShell
      title={tr("Reset your password")}
      subtitle={tr("We'll email you a secure link. It expires in 30 minutes.")}
      footer={
        <p>
          {tr("Remembered it?")}{" "}
          <Link to="/login" className="focus-ring font-medium text-primary underline-offset-4 hover:underline">
            {tr("Back to sign in")}
          </Link>
        </p>
      }
    >
      {sentTo ? (
        <div className="space-y-5">
          <FormSuccess
            title={tr("Check your inbox")}
            body={`${tr("If an account exists for")} ${sentTo}, ${tr("a reset link is on its way. Check spam if it hasn't arrived in a few minutes.")}`}
          />
          <div className="flex flex-wrap gap-3">
            <Button variant="outline" onClick={() => forgot.reset()}>
              {tr("Use a different email")}
            </Button>
            <Button asChild variant="ghost">
              <Link to="/reset-password" search={{ token: "demo" }}>
                {tr("Open the demo reset link")}
              </Link>
            </Button>
          </div>
        </div>
      ) : (
        <div className="space-y-5">
          <FormError error={error} />
          <form onSubmit={onSubmit} noValidate className="space-y-5">
            <Field label={tr("Email")} htmlFor="email" error={form.formState.errors.email?.message}>
              <Input id="email" type="email" autoComplete="email" placeholder="you@company.com" {...form.register("email")} />
            </Field>
            <SubmitButton pending={forgot.isPending}>{tr("Send reset link")}</SubmitButton>
          </form>
        </div>
      )}
    </AuthShell>
  );
}
