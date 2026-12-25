import { createFileRoute } from "@tanstack/react-router";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { CalendarCheck, CheckCircle2, Clock, FileText } from "lucide-react";

import { CTABanner, FeatureGrid, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { consultationSchema, type ConsultationValues } from "@/features/marketing/form-schemas";
import { PublicShell } from "@/layouts/public-shell";
import { useTr } from "@/i18n/provider";

type Values = ConsultationValues;

export const Route = createFileRoute("/consultation")({
  head: () =>
    meta(
      "Consultation — 45 minutes of senior diagnosis",
      "Book a paid diagnosis session with a senior expert and leave with scope, a price band and a recommended delivery shape.",
    ),
  component: ConsultationPage,
});

function ConsultationPage() {
  const tr = useTr();
  const [status, setStatus] = useState<"idle" | "success" | "error">("idle");
  const form = useForm<Values>({
    resolver: zodResolver(consultationSchema),
    defaultValues: { name: "", email: "", problem: "" },
  });

  const onSubmit = async (values: Values) => {
    setStatus("idle");
    await new Promise((r) => setTimeout(r, 700));
    if (values.email.endsWith("@example.com")) {
      form.setError("email", { message: "This domain is not accepted. Use your work email." });
      setStatus("error");
      return;
    }
    setStatus("success");
    form.reset();
  };

  return (
    <PublicShell>
      <PageHero
        eyebrow={tr("Consultation")}
        title={tr("Forty-five minutes that save you a quarter.")}
        body={tr("A senior expert reviews your situation, asks the questions that matter and writes down what should happen next.")}
      />
      <Section muted>
        <SectionIntro title={tr("What you leave with")} />
        <FeatureGrid
          columns={4}
          items={[
            { title: tr("A diagnosis"), body: tr("The real constraint, stated plainly."), icon: CheckCircle2 },
            { title: tr("A scope draft"), body: tr("Deliverables and acceptance criteria."), icon: FileText },
            { title: tr("A price band"), body: tr("What this realistically costs."), icon: Clock },
            { title: tr("A next step"), body: tr("Expert, service, team or managed outcome."), icon: CalendarCheck },
          ]}
        />
      </Section>
      <Section>
        <div className="grid gap-10 lg:grid-cols-2">
          <SectionIntro
            title={tr("Request a session")}
            body={tr("We reply within one business day with two proposed times and the expert who will run it.")}
          />
          <form onSubmit={form.handleSubmit(onSubmit)} noValidate className="space-y-4 rounded-lg border border-border bg-card p-6">
            <div className="space-y-2">
              <Label htmlFor="name">{tr("Your name")}</Label>
              <Input id="name" {...form.register("name")} aria-invalid={!!form.formState.errors.name} />
              {form.formState.errors.name ? (
                <p className="text-sm text-destructive">{form.formState.errors.name.message}</p>
              ) : null}
            </div>
            <div className="space-y-2">
              <Label htmlFor="email">{tr("Work email")}</Label>
              <Input id="email" type="email" {...form.register("email")} aria-invalid={!!form.formState.errors.email} />
              {form.formState.errors.email ? (
                <p className="text-sm text-destructive">{form.formState.errors.email.message}</p>
              ) : null}
            </div>
            <div className="space-y-2">
              <Label htmlFor="problem">{tr("What are you trying to get done?")}</Label>
              <Textarea id="problem" rows={5} {...form.register("problem")} aria-invalid={!!form.formState.errors.problem} />
              {form.formState.errors.problem ? (
                <p className="text-sm text-destructive">{form.formState.errors.problem.message}</p>
              ) : null}
            </div>
            <Button type="submit" disabled={form.formState.isSubmitting} className="w-full">
              {form.formState.isSubmitting ? tr("Sending…") : tr("Request a consultation")}
            </Button>
            {status === "success" ? (
              <p className="text-sm text-primary">{tr("Request received. We will be in touch within one business day.")}</p>
            ) : null}
            {status === "error" ? (
              <p className="text-sm text-destructive">{tr("We could not send that. Fix the highlighted field and try again.")}</p>
            ) : null}
          </form>
        </div>
      </Section>
      <CTABanner />
    </PublicShell>
  );
}
