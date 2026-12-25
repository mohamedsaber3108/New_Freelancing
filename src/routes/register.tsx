import { zodResolver } from "@hookform/resolvers/zod";
import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { motion } from "motion/react";
import { ArrowLeft, Briefcase, Building2, Landmark, UserRound } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";

import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { AuthShell } from "@/features/auth/auth-shell";
import {
  Field,
  FormError,
  GoogleButton,
  OrDivider,
  PasswordInput,
  PasswordMeter,
  SubmitButton,
} from "@/features/auth/form-parts";
import { countries, registerSchema, type RegisterValues } from "@/features/auth/schemas";
import { intentOptions } from "@/features/onboarding/config";
import { sanitizeRedirect } from "@/lib/safe-redirect";
import {
  PRIVACY_VERSION,
  TERMS_VERSION,
  useConsentStore,
} from "@/lib/consent/consent-store";
import { legalService, privacyService } from "@/services/legal";
import { useI18n } from "@/i18n/provider";
import { useRegister, useServerErrors } from "@/hooks/use-auth";
import { useAuthStore } from "@/stores/auth-store";
import type { Intent } from "@/types/auth";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/register")({
  head: () => ({
    meta: [
      { title: headText("Create your account — USAM") },
      { name: "description", content: headText("Start by telling us what you're here to do: hire, freelance, or run delivery for a business or enterprise.") },
      { property: "og:title", content: headText("Create your account — USAM") },
      { property: "og:description", content: headText("One account for hiring, freelancing and managed outcomes.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: RegisterPage,
});

const intentIcons: Record<Intent, typeof UserRound> = {
  hire: UserRound,
  freelance: Briefcase,
  business: Building2,
  enterprise: Landmark,
};

function RegisterPage() {
  const { tr, locale } = useI18n();
  const recordTermsAcceptance = useConsentStore((s) => s.recordTermsAcceptance);
  const setMarketingOptIn = useConsentStore((s) => s.setMarketingOptIn);
  const loginSearch = (() => {
    const r = sanitizeRedirect(
      typeof window !== "undefined" ? new URLSearchParams(window.location.search).get("redirect") : null,
    );
    return r ? { redirect: r } : {};
  })();
  const storedIntent = useAuthStore((s) => s.intent);
  const setIntent = useAuthStore((s) => s.setIntent);
  const [intent, setLocalIntent] = useState<Intent | null>(storedIntent);
  const navigate = useNavigate();
  const register = useRegister();
  const { error, fieldErrors, capture, reset } = useServerErrors();

  const form = useForm<RegisterValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      firstName: "",
      lastName: "",
      email: "",
      password: "",
      country: "",
      language: "en",
      // Must be explicitly checked by the user — never pre-checked (dark-pattern).
      acceptTerms: false as unknown as true,
      // Optional marketing opt-in, default OFF, never blocks registration.
      acceptMarketing: false,
    },
    mode: "onBlur",
  });

  const choose = (value: Intent) => {
    setLocalIntent(value);
    setIntent(value);
  };

  // Persist the authoritative Terms acceptance + marketing preference to the backend after the
  // account/session exists. Best-effort so offline/mock builds and transient failures never
  // block the signup UX (the backend remains the source of truth once reachable).
  const recordServerAcceptance = async (marketingOptIn: boolean) => {
    try {
      await legalService.accept({ policyType: "terms_of_service", method: "signup" });
      await legalService.accept({
        policyType: "privacy_policy",
        method: "signup",
      });
    } catch {
      /* best-effort */
    }
    try {
      await privacyService.setMarketingPreferences({ email: marketingOptIn, push: marketingOptIn });
    } catch {
      /* best-effort */
    }
  };

  const onSubmit = form.handleSubmit(async (values) => {
    if (!intent) return;
    reset();
    try {
      // Record the exact Terms/Privacy version accepted + the separate marketing choice
      // locally (evidence-of-interaction). Backend persists the authoritative record.
      recordTermsAcceptance({
        termsVersion: TERMS_VERSION,
        privacyVersion: PRIVACY_VERSION,
        method: "signup",
        locale,
      });
      setMarketingOptIn(values.acceptMarketing === true);
      await register.mutateAsync({ ...values, intent });
      // Record the AUTHORITATIVE Terms acceptance on the backend now that the account exists.
      // The local record above is only a UI cache; the server row is the source of truth.
      // Best-effort: offline/mock builds no-op gracefully.
      void recordServerAcceptance(values.acceptMarketing === true);
    } catch (raw) {
      capture(raw);
    }
  });

  if (!intent) {
    return (
      <AuthShell
        title={tr("What are you here to do?")}
        subtitle={tr("This sets up your workspace, your matching and what you see first. You can add another workspace later.")}
        width="lg"
        footer={
          <p>
            {tr("Already have an account?")}{" "}
            <Link to="/login" search={loginSearch} className="focus-ring font-medium text-primary underline-offset-4 hover:underline">
              {tr("Sign in")}
            </Link>
          </p>
        }
      >
        <div className="grid gap-3 sm:grid-cols-2">
          {intentOptions.map((option, index) => {
            const Icon = intentIcons[option.id];
            return (
              <motion.button
                key={option.id}
                type="button"
                onClick={() => choose(option.id)}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.05, duration: 0.35 }}
                className="focus-ring rounded-lg border border-border bg-card p-5 text-start transition-colors hover:border-primary/50 hover:bg-primary/5"
              >
                <Icon className="size-5 text-primary" aria-hidden />
                <p className="mt-4 font-semibold">{tr(option.title)}</p>
                <p className="mt-1 text-sm text-muted-foreground">{tr(option.body)}</p>
              </motion.button>
            );
          })}
        </div>
      </AuthShell>
    );
  }

  const chosen = intentOptions.find((o) => o.id === intent)!;

  return (
    <AuthShell
      title={tr("Create your account")}
      subtitle={`${tr("Setting you up for")}: ${tr(chosen.title.replace("I ", "").replace("represent ", ""))}.`}
      footer={
        <p>
          {tr("Already have an account?")}{" "}
          <Link to="/login" search={loginSearch} className="focus-ring font-medium text-primary underline-offset-4 hover:underline">
            {tr("Sign in")}
          </Link>
        </p>
      }
    >
      <div className="space-y-5">
        <Button variant="ghost" size="sm" onClick={() => setLocalIntent(null)} className="-ms-2">
          <ArrowLeft className="size-4 rtl:rotate-180" aria-hidden />
          {tr("Change what you're here to do")}
        </Button>

        <FormError error={error} />

        <form onSubmit={onSubmit} noValidate className="space-y-5">
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label={tr("First name")} htmlFor="firstName" error={form.formState.errors.firstName?.message}>
              <Input id="firstName" autoComplete="given-name" {...form.register("firstName")} />
            </Field>
            <Field label={tr("Last name")} htmlFor="lastName" error={form.formState.errors.lastName?.message}>
              <Input id="lastName" autoComplete="family-name" {...form.register("lastName")} />
            </Field>
          </div>

          <Field
            label={tr("Work email")}
            htmlFor="email"
            error={form.formState.errors.email?.message ?? fieldErrors?.["email"]?.[0]}
          >
            <Input id="email" type="email" autoComplete="email" placeholder={tr("you@company.com")} {...form.register("email")} />
          </Field>

          <Field label={tr("Password")} htmlFor="password" error={form.formState.errors.password?.message}>
            <PasswordInput id="password" autoComplete="new-password" {...form.register("password")} />
          </Field>
          <PasswordMeter value={form.watch("password")} />

          <div className="grid gap-4 sm:grid-cols-2">
            <Field label={tr("Country")} htmlFor="country" error={form.formState.errors.country?.message}>
              <Select value={form.watch("country")} onValueChange={(v) => form.setValue("country", v, { shouldValidate: true })}>
                <SelectTrigger id="country">
                  <SelectValue placeholder={tr("Select country")} />
                </SelectTrigger>
                <SelectContent>
                  {countries.map((c) => (
                    <SelectItem key={c} value={c}>
                      {c}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </Field>
            <Field label={tr("Language")} htmlFor="language" error={form.formState.errors.language?.message}>
              <Select
                value={form.watch("language")}
                onValueChange={(v) => form.setValue("language", v as "en" | "ar", { shouldValidate: true })}
              >
                <SelectTrigger id="language">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="en">{tr("English")}</SelectItem>
                  <SelectItem value="ar">العربية</SelectItem>
                </SelectContent>
              </Select>
            </Field>
          </div>

          {/* Mandatory contractual acceptance — Terms only. Not pre-checked. */}
          <div className="flex items-start gap-3">
            <Checkbox
              id="acceptTerms"
              checked={form.watch("acceptTerms")}
              onCheckedChange={(v) => form.setValue("acceptTerms", (v === true) as true, { shouldValidate: true })}
            />
            <Label htmlFor="acceptTerms" className="text-sm font-normal leading-relaxed">
              {tr("I agree to the")}{" "}
              <Link to="/legal/terms" className="text-primary underline-offset-4 hover:underline">
                {tr("Terms of Service")}
              </Link>
              .
            </Label>
          </div>
          {form.formState.errors.acceptTerms ? (
            <p role="alert" className="text-xs font-medium text-destructive">
              {form.formState.errors.acceptTerms.message}
            </p>
          ) : null}

          {/* Privacy is an acknowledgement (notice), NOT a bundled consent. */}
          <p className="text-xs leading-relaxed text-muted-foreground">
            {tr("By creating an account, you acknowledge that you have read the")}{" "}
            <Link to="/legal/privacy" className="text-primary underline underline-offset-4">
              {tr("Privacy Notice")}
            </Link>
            {tr(", which explains how USAM processes personal data.")}
          </p>

          {/* Marketing is a separate, optional, unchecked opt-in. Never blocks registration. */}
          <div className="flex items-start gap-3">
            <Checkbox
              id="acceptMarketing"
              checked={form.watch("acceptMarketing")}
              onCheckedChange={(v) => form.setValue("acceptMarketing", v === true)}
            />
            <Label htmlFor="acceptMarketing" className="text-sm font-normal leading-relaxed">
              {tr(
                "Send me product news, offers, and marketing communications. I can unsubscribe at any time.",
              )}{" "}
              <span className="text-muted-foreground">({tr("Optional")})</span>
            </Label>
          </div>

          <SubmitButton pending={register.isPending}>{tr("Create account")}</SubmitButton>
        </form>

        <OrDivider />
        <GoogleButton label={tr("Sign up with Google")} onClick={() => void navigate({ to: "/oauth/google/callback" })} />

        <p className="text-xs text-muted-foreground">
          {tr("Demo hint: an email ending in")} <code>@example.com</code> {tr("shows the “already registered” state.")}
        </p>
      </div>
    </AuthShell>
  );
}
