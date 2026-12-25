import { createFileRoute } from "@tanstack/react-router";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { Building2, LifeBuoy, Mail } from "lucide-react";

import { PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { contactSchema, type ContactValues } from "@/features/marketing/form-schemas";
import { PublicShell } from "@/layouts/public-shell";
import { useTr } from "@/i18n/provider";

type Values = ContactValues;

export const Route = createFileRoute("/contact")({
  head: () =>
    meta(
      "Contact — talk to the team",
      "Ask about enterprise, partnerships, press or support. We reply within one business day.",
    ),
  component: ContactPage,
});

function ContactPage() {
  const tr = useTr();
  const [sent, setSent] = useState(false);
  const [failed, setFailed] = useState(false);
  const form = useForm<Values>({
    resolver: zodResolver(contactSchema),
    defaultValues: { name: "", email: "", company: "", message: "" },
  });

  const onSubmit = async (values: Values) => {
    setFailed(false);
    await new Promise((r) => setTimeout(r, 600));
    if (values.message.toLowerCase().includes("spam")) {
      setFailed(true);
      return;
    }
    setSent(true);
    form.reset();
  };

  return (
    <PublicShell>
      <PageHero eyebrow={tr("Contact")} title={tr("Talk to a human.")} body={tr("Enterprise, partnerships, press or support — this form reaches the right team.")} />
      <Section>
        <div className="grid gap-10 lg:grid-cols-[1fr_1.2fr]">
          <div>
            <SectionIntro title={tr("Where to reach us")} />
            <ul className="mt-8 space-y-5">
              {[
                { Icon: Building2, title: "Enterprise", body: tr("Workforce, vendors and procurement conversations.") },
                { Icon: LifeBuoy, title: "Support", body: tr("Existing engagement questions and resolution.") },
                { Icon: Mail, title: "General", body: tr("Everything else, including press and partnerships.") },
              ].map(({ Icon, title, body }) => (
                <li key={title} className="flex gap-3">
                  <span className="grid size-9 shrink-0 place-items-center rounded-lg border border-border text-primary">
                    <Icon className="size-4" aria-hidden />
                  </span>
                  <span>
                    <span className="block text-sm font-semibold">{tr(title)}</span>
                    <span className="block text-sm text-muted-foreground">{tr(body)}</span>
                  </span>
                </li>
              ))}
            </ul>
          </div>
          <form onSubmit={form.handleSubmit(onSubmit)} noValidate className="space-y-4 rounded-lg border border-border bg-card p-6">
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="name">{tr("Name")}</Label>
                <Input id="name" {...form.register("name")} aria-invalid={!!form.formState.errors.name} />
                {form.formState.errors.name ? (
                  <p className="text-sm text-destructive">{form.formState.errors.name.message}</p>
                ) : null}
              </div>
              <div className="space-y-2">
                <Label htmlFor="company">{tr("Company (optional")}{")"}</Label>
                <Input id="company" {...form.register("company")} />
              </div>
            </div>
            <div className="space-y-2">
              <Label htmlFor="email">{tr("Email")}</Label>
              <Input id="email" type="email" {...form.register("email")} aria-invalid={!!form.formState.errors.email} />
              {form.formState.errors.email ? (
                <p className="text-sm text-destructive">{form.formState.errors.email.message}</p>
              ) : null}
            </div>
            <div className="space-y-2">
              <Label htmlFor="message">{tr("Message")}</Label>
              <Textarea id="message" rows={6} {...form.register("message")} aria-invalid={!!form.formState.errors.message} />
              {form.formState.errors.message ? (
                <p className="text-sm text-destructive">{form.formState.errors.message.message}</p>
              ) : null}
            </div>
            <Button type="submit" disabled={form.formState.isSubmitting}>
              {form.formState.isSubmitting ? tr("Sending…") : tr("Send message")}
            </Button>
            {sent ? <p className="text-sm text-primary">{tr("Thanks — we will reply within one business day.")}</p> : null}
            {failed ? (
              <p className="text-sm text-destructive">{tr("That message could not be sent. Please edit it and try again.")}</p>
            ) : null}
          </form>
        </div>
      </Section>
    </PublicShell>
  );
}
