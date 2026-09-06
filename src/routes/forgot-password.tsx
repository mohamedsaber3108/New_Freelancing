import { zodResolver } from "@hookform/resolvers/zod";
import { createFileRoute, Link } from "@tanstack/react-router";
import { useForm } from "react-hook-form";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { AuthShell } from "@/features/auth/auth-shell";
import { Field, FormError, FormSuccess, SubmitButton } from "@/features/auth/form-parts";
import { forgotPasswordSchema, type ForgotPasswordValues } from "@/features/auth/schemas";
import { useForgotPassword, useServerErrors } from "@/hooks/use-auth";

export const Route = createFileRoute("/forgot-password")({
  head: () => ({
    meta: [
      { title: "Reset your password — Ovria" },
      { name: "description", content: "Request a secure password reset link for your Ovria account." },
      { property: "og:title", content: "Reset your password — Ovria" },
      { property: "og:description", content: "Request a password reset link." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: ForgotPasswordPage,
});

function ForgotPasswordPage() {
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
      title="Reset your password"
      subtitle="We'll email you a secure link. It expires in 30 minutes."
      footer={
        <p>
          Remembered it?{" "}
          <Link to="/login" className="focus-ring font-medium text-primary underline-offset-4 hover:underline">
            Back to sign in
          </Link>
        </p>
      }
    >
      {sentTo ? (
        <div className="space-y-5">
          <FormSuccess
            title="Check your inbox"
            body={`If an account exists for ${sentTo}, a reset link is on its way. Check spam if it hasn't arrived in a few minutes.`}
          />
          <div className="flex flex-wrap gap-3">
            <Button variant="outline" onClick={() => forgot.reset()}>
              Use a different email
            </Button>
            <Button asChild variant="ghost">
              <Link to="/reset-password" search={{ token: "demo" }}>
                Open the demo reset link
              </Link>
            </Button>
          </div>
        </div>
      ) : (
        <div className="space-y-5">
          <FormError error={error} />
          <form onSubmit={onSubmit} noValidate className="space-y-5">
            <Field label="Email" htmlFor="email" error={form.formState.errors.email?.message}>
              <Input id="email" type="email" autoComplete="email" placeholder="you@company.com" {...form.register("email")} />
            </Field>
            <SubmitButton pending={forgot.isPending}>Send reset link</SubmitButton>
          </form>
        </div>
      )}
    </AuthShell>
  );
}
