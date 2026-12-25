/** Shared building blocks for every offering detail surface. */
import { useState, type ReactNode } from "react";
import { Link } from "@tanstack/react-router";
import { BadgeCheck, FileText, Gauge, GitBranch, MessageSquare, Sparkles, UserCheck } from "lucide-react";

import { PriceDisplay, Rating, Text } from "@/design-system/primitives";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Panel } from "@/design-system/primitives";
import { Container, Section } from "@/components/marketing/page-kit";
import { Separator } from "@/components/ui/separator";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { cn } from "@/lib/utils";
import type { CaseStudy, ReviewEntry, SimilarRef } from "@/types/offering";
import { useTr } from "@/i18n/provider";

export function DetailSection({
  id,
  title,
  description,
  action,
  children,
  muted,
}: {
  id: string;
  title: string;
  description?: string;
  action?: ReactNode;
  children: ReactNode;
  muted?: boolean;
}) {
  const tr = useTr();
  return (
    <section id={id} className={cn("scroll-mt-24 py-10", muted && "bg-muted/30")}>
      <Container>
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div className="space-y-1.5">
            <h2 className="text-xl font-semibold tracking-[-0.02em] sm:text-2xl">{tr(title)}</h2>
            {description ? (
              <p className="max-w-2xl text-sm text-muted-foreground">{tr(description)}</p>
            ) : null}
          </div>
          {action}
        </div>
        <div className="mt-6">{children}</div>
      </Container>
    </section>
  );
}

export function SectionNav({ items }: { items: { id: string; label: string }[] }) {
  const tr = useTr();
  return (
    <nav
      aria-label={tr("On this page")}
      className="sticky top-16 z-20 border-y border-border bg-background/85 backdrop-blur"
    >
      <Container>
        <ul className="-mx-1 flex gap-1 overflow-x-auto py-2 text-sm">
          {items.map((item) => (
            <li key={item.id}>
              <a
                href={`#${item.id}`}
                className="focus-ring inline-block whitespace-nowrap rounded-full px-3 py-1.5 text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
              >
                {tr(item.label)}
              </a>
            </li>
          ))}
        </ul>
      </Container>
    </nav>
  );
}

export function MetaRow({ items }: { items: { label: string; value: ReactNode }[] }) {
  const tr = useTr();
  return (
    <dl className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {items.map((item) => (
        <div key={item.label} className="space-y-1">
          <dt className="text-xs uppercase tracking-wide text-muted-foreground">{tr(item.label)}</dt>
          <dd className="text-sm font-medium">{item.value}</dd>
        </div>
      ))}
    </dl>
  );
}

export function AskAiButton({ subject, context }: { subject: string; context: string[] }) {
  const tr = useTr();
  const [open, setOpen] = useState(false);
  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button type="button" variant="outline">
          <Sparkles className="size-4" aria-hidden />
          {tr("Ask AI")}
        </Button>
      </DialogTrigger>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>{tr("Ask AI about")}{" "}{subject}</DialogTitle>
          <DialogDescription>
            {tr("The assistant reads the same evidence you see here — proof of work, reviews, pricing and availability — and answers against your problem statement.")}
          </DialogDescription>
        </DialogHeader>
        <ul className="space-y-2 text-sm">
          {context.map((line) => (
            <li key={line} className="flex gap-2 rounded-lg bg-muted/50 p-3">
              <Sparkles className="mt-0.5 size-4 shrink-0 text-primary" aria-hidden />
              <span>{line}</span>
            </li>
          ))}
        </ul>
        <p className="text-xs text-muted-foreground">
          {tr("Full assistant conversations open inside your workspace once you are signed in.")}
        </p>
      </DialogContent>
    </Dialog>
  );
}

const evidenceIcon = {
  document: FileText,
  dashboard: Gauge,
  repository: GitBranch,
  reference: UserCheck,
} as const;

export function CaseStudyCard({ study }: { study: CaseStudy }) {
  const tr = useTr();
  const verificationTone =
    study.verification.status === "verified"
      ? "text-success"
      : study.verification.status === "client_confirmed"
        ? "text-primary"
        : "text-muted-foreground";

  return (
    <Panel padding="lg" className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold">{tr(study.title)}</h3>
          <p className="text-sm text-muted-foreground">
            {study.client} · {tr(study.industry)}
          </p>
        </div>
        <span className={cn("inline-flex items-center gap-1.5 text-xs font-medium", verificationTone)}>
          <BadgeCheck className="size-4" aria-hidden />
          {study.verification.status === "verified"
            ? tr("Platform verified")
            : study.verification.status === "client_confirmed"
              ? tr("Client confirmed")
              : tr("Self reported")}
        </span>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <Field label={tr("Problem")} value={study.problem} />
        <Field label={tr("Context")} value={study.context} />
        <Field label={tr("Role")} value={study.role} />
        <Field label={tr("Result")} value={study.result} />
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <List label={tr("Approach")} items={study.approach} />
        <List label={tr("Deliverables")} items={study.deliverables} />
      </div>

      <div className="flex flex-wrap gap-1.5">
        {study.technology.map((tech) => (
          <Badge key={tech} variant="secondary" className="text-[11px]">
            {tech}
          </Badge>
        ))}
      </div>

      <Separator />

      <div className="grid gap-4 sm:grid-cols-3">
        {study.metrics.map((metric) => (
          <div key={metric.label}>
            <p className="text-xs uppercase tracking-wide text-muted-foreground">{tr(metric.label)}</p>
            <p className="text-lg font-semibold">
              {metric.delta ?? ""}
              {metric.value}
            </p>
          </div>
        ))}
      </div>

      <div className="flex flex-wrap gap-2">
        {study.evidence.map((evidence) => {
          const Icon = evidenceIcon[evidence.type];
          return (
            <span
              key={evidence.label}
              className="inline-flex items-center gap-1.5 rounded-full border border-border px-3 py-1 text-xs text-muted-foreground"
            >
              <Icon className="size-3.5" aria-hidden />
              {tr(evidence.label)}
            </span>
          );
        })}
      </div>

      <p className="text-xs text-muted-foreground">
        {tr("Verified by")}{" "}{tr(study.verification.verifiedBy)}{" "}{tr("on")}{" "}{study.verification.at}
      </p>
    </Panel>
  );
}

function Field({ label, value }: { label: string; value: string }) {
  const tr = useTr();
  return (
    <div className="space-y-1">
      <p className="text-xs uppercase tracking-wide text-muted-foreground">{tr(label)}</p>
      <p className="text-sm">{value}</p>
    </div>
  );
}

export function List({ label, items }: { label: string; items: string[] }) {
  const tr = useTr();
  return (
    <div className="space-y-1.5">
      <p className="text-xs uppercase tracking-wide text-muted-foreground">{tr(label)}</p>
      <ul className="space-y-1.5 text-sm">
        {items.map((entry) => (
          <li key={entry} className="flex gap-2">
            <span className="mt-2 size-1.5 shrink-0 rounded-full bg-primary" aria-hidden />
            <span>{entry}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function ReviewList({ reviews }: { reviews: ReviewEntry[] }) {
  const tr = useTr();
  return (
    <div className="grid gap-4 md:grid-cols-2">
      {reviews.map((review) => (
        <Panel key={review.id} className="space-y-3">
          <div className="flex items-start justify-between gap-3">
            <div>
              <p className="text-sm font-medium">{review.author}</p>
              <p className="text-xs text-muted-foreground">{review.role}</p>
            </div>
            <Rating value={review.rating} />
          </div>
          <p className="text-sm text-muted-foreground">{tr(review.body)}</p>
          <p className="text-xs text-success">{review.outcome}</p>
        </Panel>
      ))}
    </div>
  );
}

export function SimilarRail({ title, items }: { title: string; items: SimilarRef[] }) {
  const tr = useTr();
  return (
    <div className="grid gap-4 md:grid-cols-3">
      {items.map((item) => (
        <Panel key={item.id} interactive className="flex h-full flex-col gap-3">
          <div>
            <h3 className="text-sm font-semibold">{tr(item.title)}</h3>
            <p className="line-clamp-2 text-xs text-muted-foreground">{tr(item.subtitle)}</p>
          </div>
          <div className="mt-auto flex items-center justify-between gap-2">
            <Rating value={item.rating} />
            <PriceDisplay price={item.price} suffix={item.priceSuffix} size="sm" />
          </div>
          <SimilarLink item={item} label={`${tr("View")} ${title.toLowerCase()}`} />
        </Panel>
      ))}
    </div>
  );
}

function SimilarLink({ item, label }: { item: SimilarRef; label: string }) {
  const tr = useTr();
  const button = (to: ReactNode) => (
    <Button asChild variant="outline" size="sm">
      {to}
    </Button>
  );
  switch (item.kind) {
    case "talent":
      return button(<Link to="/talent/$username" params={{ username: item.slug }}>{tr(label)}</Link>);
    case "service":
      return button(<Link to="/services/$slug" params={{ slug: item.slug }}>{tr(label)}</Link>);
    case "solution":
      return button(<Link to="/solutions/$slug" params={{ slug: item.slug }}>{tr(label)}</Link>);
    case "team":
      return button(<Link to="/teams/$teamId" params={{ teamId: item.slug }}>{tr(label)}</Link>);
    default:
      return button(<Link to="/experts/$expertId" params={{ expertId: item.slug }}>{tr(label)}</Link>);
  }
}

export function ContactActions({ label = "Message" }: { label?: string }) {
  const tr = useTr();
  return (
    <Button type="button" variant="outline">
      <MessageSquare className="size-4" aria-hidden />
      {tr(label)}
    </Button>
  );
}

export function OfferingFootnote({ children }: { children: ReactNode }) {
  return (
    <Section>
      <Text token="caption" className="text-center text-muted-foreground">
        {children}
      </Text>
    </Section>
  );
}
