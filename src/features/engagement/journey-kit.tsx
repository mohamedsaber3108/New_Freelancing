/** Shared shell, formatting and confirmation primitives for the hiring journey. */
import { money } from "@/design-system/money-text";
import { Link } from "@tanstack/react-router";
import { AlertTriangle, ArrowRight, Check } from "lucide-react";
import type { ReactNode } from "react";
import { useState } from "react";

import { Container } from "@/components/marketing/page-kit";
import { Panel, SectionHeading, Stepper, Text } from "@/design-system/primitives";
import { PublicShell } from "@/layouts/public-shell";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { useI18n } from "@/i18n/provider";
import { JOURNEY_STEPS } from "@/stores/engagement-store";
import { cn } from "@/lib/utils";
import { useTr } from "@/i18n/provider";

export { money };

export function JourneyPage({
  step,
  eyebrow,
  title,
  description,
  action,
  children,
}: {
  step: number;
  eyebrow: string;
  title: string;
  description: string;
  action?: ReactNode;
  children: ReactNode;
}) {
  const tr = useTr();
  return (
    <PublicShell>
      <div className="border-b border-border bg-muted/30 py-6">
        <Container>
          <Stepper steps={JOURNEY_STEPS.map((name) => tr(name))} current={step} />
        </Container>
      </div>
      <section className="py-10">
        <Container>
          <div className="space-y-8">
            <SectionHeading
              titleAs="h1"
              eyebrow={tr(eyebrow)}
              title={tr(title)}
              description={tr(description)}
              {...(action ? { action } : {})}
            />
            {children}
          </div>
        </Container>
      </section>
    </PublicShell>
  );
}

/** Shown when someone deep-links into a step before completing the previous one. */
export function StepGate({
  title,
  body,
  to,
  cta,
}: {
  title: string;
  body: string;
  to: "/discover" | "/discover/matches" | "/discover/shortlist" | "/discover/proposal" | "/discover/contract";
  cta: string;
}) {
  const tr = useTr();
  return (
    <Panel variant="outline" padding="lg" className="space-y-3 text-center">
      <AlertTriangle className="mx-auto size-6 text-warning" aria-hidden />
      <Text as="h3" token="h4">
        {tr(title)}
      </Text>
      <Text className="mx-auto max-w-md text-sm text-muted-foreground">{tr(body)}</Text>
      <Button asChild>
        <Link to={to}>
          {tr(cta)} <ArrowRight className="size-4 rtl:-scale-x-100" aria-hidden />
        </Link>
      </Button>
    </Panel>
  );
}

export function KeyValue({ label, value }: { label: string; value: ReactNode }) {
  const tr = useTr();
  return (
    <div className="space-y-1">
      <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">{tr(label)}</p>
      <div className="text-sm text-foreground">{typeof value === "string" ? tr(value) : value}</div>
    </div>
  );
}

export function Bullets({ items, tone = "neutral" }: { items: string[]; tone?: "neutral" | "positive" }) {
  const { tr } = useI18n();
  return (
    <ul className="space-y-2">
      {items.map((item) => (
        <li key={item} className="flex gap-2 text-sm text-muted-foreground">
          <Check
            className={cn("mt-0.5 size-4 shrink-0", tone === "positive" ? "text-success" : "text-primary")}
            aria-hidden
          />
          <span>{tr(item)}</span>
        </li>
      ))}
    </ul>
  );
}

/**
 * Financial and contractual actions never fire from a single click:
 * they open an explicit review dialog with a required acknowledgement.
 */
export function ConfirmAction({
  trigger,
  title,
  description,
  details,
  acknowledgement,
  confirmLabel,
  pending,
  error,
  onConfirm,
  tone = "primary",
}: {
  trigger: ReactNode;
  title: string;
  description: string;
  details: { label: string; value: ReactNode }[];
  acknowledgement: string;
  confirmLabel: string;
  pending?: boolean;
  error?: string | null;
  onConfirm: () => void;
  tone?: "primary" | "destructive";
}) {
  const tr = useTr();
  const [open, setOpen] = useState(false);
  const [checked, setChecked] = useState(false);

  return (
    <>
      <span
        onClick={() => {
          setChecked(false);
          setOpen(true);
        }}
        className="contents"
      >
        {trigger}
      </span>
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle>{tr(title)}</DialogTitle>
            <DialogDescription>{tr(description)}</DialogDescription>
          </DialogHeader>
          <dl className="space-y-2 rounded-lg border border-border bg-muted/40 p-4">
            {details.map((detail) => (
              <div key={detail.label} className="flex items-start justify-between gap-6 text-sm">
                <dt className="text-muted-foreground">{tr(detail.label)}</dt>
                <dd className="text-end font-medium">{detail.value}</dd>
              </div>
            ))}
          </dl>
          <label className="flex items-start gap-3 text-sm">
            <Checkbox
              checked={checked}
              onCheckedChange={(value) => setChecked(value === true)}
              aria-label={tr(acknowledgement)}
            />
            <span className="text-muted-foreground">{tr(acknowledgement)}</span>
          </label>
          {error ? (
            <p role="alert" className="text-sm text-error">
              {error}
            </p>
          ) : null}
          <DialogFooter>
            <Button variant="ghost" onClick={() => setOpen(false)} disabled={pending}>
              {tr("Cancel")}
            </Button>
            <Button
              variant={tone === "destructive" ? "destructive" : "default"}
              disabled={!checked || pending}
              onClick={onConfirm}
            >
              {pending ? tr("Processing…") : tr(confirmLabel)}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
