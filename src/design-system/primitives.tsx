import { cva, type VariantProps } from "class-variance-authority";
import {
  BadgeCheck,
  Building2,
  CircleDot,
  Sparkles,
  Star,
  TrendingUp,
  type LucideIcon,
} from "lucide-react";
import type { ComponentProps, ReactNode } from "react";

import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { LazyTooltip } from "@/components/ui/lazy-tooltip";
import { typography, type TypographyToken } from "@/design-system/tokens";
import { useI18n, useTr } from "@/i18n/provider";
import { cn } from "@/lib/utils";
import type { Availability, EngagementType, Money, ProviderType, VerificationLevel } from "@/types";

/* ---------------------------------- text --------------------------------- */

export function Text({
  as: Tag = "p",
  token = "body",
  className,
  children,
}: {
  as?: "h1" | "h2" | "h3" | "h4" | "p" | "span" | "div";
  token?: TypographyToken;
  className?: string;
  children: ReactNode;
}) {
  return <Tag className={cn(typography[token], className)}>{children}</Tag>;
}

export function SectionHeading({
  eyebrow,
  title,
  description,
  action,
  titleAs: TitleTag = "h2",
}: {
  eyebrow?: string;
  title: string;
  description?: string;
  action?: ReactNode;
  titleAs?: "h1" | "h2" | "h3";
}) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-4">
      <div className="space-y-1.5">
        {eyebrow ? <p className={typography.label}>{eyebrow}</p> : null}
        <TitleTag className={typography.h3}>{title}</TitleTag>
        {description ? (
          <p className="max-w-2xl text-sm text-muted-foreground">{description}</p>
        ) : null}
      </div>
      {action}
    </div>
  );
}

/* --------------------------------- surfaces -------------------------------- */

const panelVariants = cva("rounded-xl transition-shadow", {
  variants: {
    variant: {
      solid: "border border-border bg-card shadow-xs2",
      glass: "surface-glass",
      muted: "border border-border bg-muted/40",
      outline: "border border-dashed border-border bg-transparent",
      brand: "border border-primary/25 bg-primary/5",
    },
    padding: { none: "p-0", sm: "p-4", md: "p-5", lg: "p-6 sm:p-8" },
    interactive: { true: "hover:shadow-elevated focus-within:shadow-elevated", false: "" },
  },
  defaultVariants: { variant: "solid", padding: "md", interactive: false },
});

export function Panel({
  className,
  variant,
  padding,
  interactive,
  ...props
}: ComponentProps<"div"> & VariantProps<typeof panelVariants>) {
  return (
    <div className={cn(panelVariants({ variant, padding, interactive }), className)} {...props} />
  );
}

/* ---------------------------------- stats --------------------------------- */

export function StatCard({
  label,
  value,
  delta,
  icon: Icon,
  tone = "neutral",
}: {
  label: string;
  value: ReactNode;
  delta?: string;
  icon?: LucideIcon;
  tone?: "neutral" | "success" | "warning" | "error";
}) {
  return (
    <Panel className="space-y-2">
      <div className="flex items-center justify-between gap-2">
        <p className={typography.label}>{label}</p>
        {Icon ? <Icon className="size-4 text-muted-foreground" aria-hidden /> : null}
      </div>
      <p className="text-2xl font-semibold tracking-[-0.02em]">{value}</p>
      {delta ? (
        <p
          className={cn(
            "inline-flex items-center gap-1 text-xs font-medium",
            tone === "success" && "text-success",
            tone === "warning" && "text-warning",
            tone === "error" && "text-error",
            tone === "neutral" && "text-muted-foreground",
          )}
        >
          <TrendingUp className="size-3.5 rtl:-scale-x-100" aria-hidden />
          {delta}
        </p>
      ) : null}
    </Panel>
  );
}

/* --------------------------------- badges --------------------------------- */

const verificationCopy: Record<VerificationLevel, string> = {
  unverified: "Unverified",
  email: "Email verified",
  identity: "ID verified",
  business: "Business verified",
  enterprise: "Enterprise verified",
};

export function VerificationBadge({ level }: { level: VerificationLevel }) {
  const tr = useTr();
  if (level === "unverified") {
    return (
      <Badge variant="outline" className="gap-1 text-muted-foreground">
        <CircleDot className="size-3" aria-hidden />
        {tr(verificationCopy[level])}
      </Badge>
    );
  }
  return (
    <LazyTooltip content="Checked by the platform trust layer">
      <Badge variant="outline" className="gap-1 border-info/30 bg-info/10 text-info">
        <BadgeCheck className="size-3" aria-hidden />
        {tr(verificationCopy[level])}
      </Badge>
    </LazyTooltip>
  );
}

const providerLabels: Record<ProviderType, string> = {
  freelancer: "Freelancer",
  specialist: "Specialist",
  expert: "Expert",
  consultant: "Consultant",
  team: "Team",
  agency: "Agency",
  company: "Company",
};

export function ProviderBadge({ type }: { type: ProviderType }) {
  const tr = useTr();
  return (
    <Badge variant="secondary" className="gap-1">
      <Building2 className="size-3" aria-hidden />
      {tr(providerLabels[type])}
    </Badge>
  );
}

const engagementLabels: Record<EngagementType, string> = {
  talent_hire: "Talent hire",
  service: "Service",
  consultation: "Consultation",
  solution: "Solution",
  custom_project: "Custom project",
  team: "Team",
  managed_outcome: "Managed outcome",
  retainer: "Retainer",
  continuation: "Continuation",
};

export function EngagementBadge({ type }: { type: EngagementType }) {
  const tr = useTr();
  return (
    <Badge variant="outline" className="border-primary/25 bg-primary/8 text-primary">
      {tr(engagementLabels[type])}
    </Badge>
  );
}

export function OutcomeBadge({ label }: { label: string }) {
  const tr = useTr();
  return (
    <Badge variant="outline" className="gap-1 border-success/30 bg-success/10 text-success">
      <Sparkles className="size-3" aria-hidden />
      {tr(label)}
    </Badge>
  );
}

const availabilityCopy: Record<Availability, { label: string; className: string }> = {
  available: { label: "Available now", className: "bg-success" },
  limited: { label: "Limited capacity", className: "bg-warning" },
  booked: { label: "Booked", className: "bg-error" },
  unavailable: { label: "Unavailable", className: "bg-muted-foreground" },
};

export function AvailabilityIndicator({ status }: { status: Availability }) {
  const tr = useTr();
  const config = availabilityCopy[status];
  return (
    <span className="inline-flex items-center gap-2 text-xs text-muted-foreground">
      <span className={cn("size-2 rounded-full", config.className)} aria-hidden />
      {tr(config.label)}
    </span>
  );
}

export function CapacityIndicator({ pct }: { pct: number }) {
  const tr = useTr();
  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between text-xs text-muted-foreground">
        <span>{tr("Capacity used")}</span>
        <span>{pct}%</span>
      </div>
      <Progress value={pct} aria-label={`${tr("Capacity")} ${pct}%`} />
    </div>
  );
}

export function Rating({ value, count }: { value: number; count?: number }) {
  return (
    <span className="inline-flex items-center gap-1 text-sm">
      <Star className="size-3.5 fill-warning text-warning" aria-hidden />
      <span className="font-medium">{value.toFixed(1)}</span>
      {count !== undefined ? <span className="text-muted-foreground">({count})</span> : null}
    </span>
  );
}

export function PriceDisplay({
  price,
  suffix,
  size = "md",
}: {
  price: Money | null;
  suffix?: string;
  size?: "sm" | "md" | "lg";
}) {
  const { formatMoney, tr } = useI18n();
  if (!price) return <span className="text-sm text-muted-foreground">{tr("Custom pricing")}</span>;
  return (
    <span
      className={cn(
        "font-semibold tracking-[-0.01em]",
        size === "sm" && "text-sm",
        size === "md" && "text-base",
        size === "lg" && "text-xl",
      )}
    >
      {formatMoney(price.amount, price.currency)}
      {suffix ? <span className="text-xs font-normal text-muted-foreground"> {tr(suffix)}</span> : null}
    </span>
  );
}

export function MatchScore({ score, size = "md" }: { score: number; size?: "sm" | "md" }) {
  const tone =
    score >= 85 ? "text-success" : score >= 70 ? "text-warning" : "text-muted-foreground";
  const tr = useTr();
  return (
    <div className="flex items-center gap-2">
      <div
        className={cn(
          "relative grid place-items-center rounded-full border border-border bg-accent p-[2px]",
          size === "md" ? "size-11" : "size-9",
        )}
      >
        <span
          className={cn(
            "grid size-full place-items-center rounded-full bg-card font-semibold",
            size === "md" ? "text-sm" : "text-xs",
            tone,
          )}
        >
          {score}
        </span>
      </div>
      <span className="text-xs text-muted-foreground">{tr("AI match")}</span>
    </div>
  );
}

export function MatchExplanation({ reasons }: { reasons: string[] }) {
  const tr = useTr();
  return (
    <ul className="space-y-1.5">
      {reasons.map((reason) => (
        <li key={reason} className="flex gap-2 text-xs text-muted-foreground">
          <Sparkles className="mt-0.5 size-3 shrink-0 text-primary" aria-hidden />
          <span>{tr(reason)}</span>
        </li>
      ))}
    </ul>
  );
}

/* --------------------------------- process -------------------------------- */

export function Stepper({
  steps,
  current,
  orientation = "horizontal",
}: {
  steps: string[];
  current: number;
  orientation?: "horizontal" | "vertical";
}) {
  return (
    <ol
      className={cn(
        "flex gap-3",
        orientation === "horizontal" ? "flex-wrap items-center" : "flex-col",
      )}
    >
      {steps.map((step, index) => {
        const state = index < current ? "done" : index === current ? "active" : "todo";
        return (
          <li key={step} className="flex items-center gap-2">
            <span
              aria-current={state === "active" ? "step" : undefined}
              className={cn(
                "grid size-6 place-items-center rounded-full text-[11px] font-semibold",
                state === "done" && "bg-success/15 text-success",
                state === "active" && "bg-primary text-primary-foreground",
                state === "todo" && "bg-muted text-muted-foreground",
              )}
            >
              {index + 1}
            </span>
            <span
              className={cn(
                "text-xs",
                state === "todo" ? "text-muted-foreground" : "font-medium text-foreground",
              )}
            >
              {step}
            </span>
          </li>
        );
      })}
    </ol>
  );
}
