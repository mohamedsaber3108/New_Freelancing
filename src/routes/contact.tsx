import { createFileRoute } from "@tanstack/react-router";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { z } from "zod";
import { Building2, LifeBuoy, Mail } from "lucide-react";

import { PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { PublicShell } from "@/layouts/public-shell";

const schema = z.object({
  name: z.string().min(2, "Tell us who you are"),
  email: z.string().email("Enter a valid email"),
  company: z.string().optional(),
  message: z.string().min(10, "A little more detail helps us route this"),
});
type Values = z.infer<typeof schema>;

export const Route = createFileRoute("/contact")({
  head: () =>
    meta(
      "Contact — talk to the team",
      "Ask about enterprise, partnerships, press or support. We reply within one business day.",
    ),
  component: ContactPage,
});

function ContactPage() {
  const [sent, setSent] = useState(false);
  const [failed, setFailed] = useState(false);
  const form = useForm<Values>({
    resolver: zodResolver(schema),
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
      <PageHero eyebrow="Contact" title="Talk to a human." body="Enterprise, partnerships, press or support — this form reaches the right team." />
      <Section>
        <div className="grid gap-10 lg:grid-cols-[1fr_1.2fr]">
          <div>
            <SectionIntro title="Where to reach us" />
            <ul className="mt-8 space-y-5">
              {[
                { Icon: Building2, title: "Enterprise", body: "Workforce, vendors and procurement conversations." },
                { Icon: LifeBuoy, title: "Support", body: "Existing engagement questions and resolution." },
                { Icon: Mail, title: "General", body: "Everything else, including press and partnerships." },
              ].map(({ Icon, title, body }) => (
                <li key={title} className="flex gap-3">
                  <span className="grid size-9 shrink-0 place-items-center rounded-lg border border-border/70 text-primary">
                    <Icon className="size-4" aria-hidden />
                  </span>
                  <span>
                    <span className="block text-sm font-semibold">{title}</span>
                    <span className="block text-sm text-muted-foreground">{body}</span>
                  </span>
                </li>
              ))}
            </ul>
          </div>
          <form onSubmit={form.handleSubmit(onSubmit)} noValidate className="space-y-4 rounded-2xl border border-border/70 bg-card p-6">
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="name">Name</Label>
                <Input id="name" {...form.register("name")} aria-invalid={!!form.formState.errors.name} />
                {form.formState.errors.name ? (
                  <p className="text-sm text-destructive">{form.formState.errors.name.message}</p>
                ) : null}
              </div>
              <div className="space-y-2">
                <Label htmlFor="company">Company (optional)</Label>
                <Input id="company" {...form.register("company")} />
              </div>
            </div>
            <div className="space-y-2">
              <Label htmlFor="email">Email</Label>
              <Input id="email" type="email" {...form.register("email")} aria-invalid={!!form.formState.errors.email} />
              {form.formState.errors.email ? (
                <p className="text-sm text-destructive">{form.formState.errors.email.message}</p>
              ) : null}
            </div>
            <div className="space-y-2">
              <Label htmlFor="message">Message</Label>
              <Textarea id="message" rows={6} {...form.register("message")} aria-invalid={!!form.formState.errors.message} />
              {form.formState.errors.message ? (
                <p className="text-sm text-destructive">{form.formState.errors.message.message}</p>
              ) : null}
            </div>
            <Button type="submit" disabled={form.formState.isSubmitting}>
              {form.formState.isSubmitting ? "Sending…" : "Send message"}
            </Button>
            {sent ? <p className="text-sm text-primary">Thanks — we will reply within one business day.</p> : null}
            {failed ? (
              <p className="text-sm text-destructive">That message could not be sent. Please edit it and try again.</p>
            ) : null}
          </form>
        </div>
      </Section>
    </PublicShell>
  );
}
