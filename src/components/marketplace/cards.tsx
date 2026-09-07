import { motion } from "motion/react";
import { ArrowRight, Clock, MapPin, ShieldCheck, Users } from "lucide-react";
import type { ReactNode } from "react";

import {
  AvailabilityIndicator,
  CapacityIndicator,
  EngagementBadge,
  MatchExplanation,
  MatchScore,
  OutcomeBadge,
  Panel,
  PriceDisplay,
  ProviderBadge,
  Rating,
  VerificationBadge,
} from "@/design-system/primitives";
import { fadeUp, stagger } from "@/animations/presets";
import { useMotionVariants } from "@/animations/use-reduced-motion";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";
import type { ProofOfWork, Provider, Review, Service, Solution, Team } from "@/types";

function initials(name: string) {
  return name
    .split(" ")
    .map((part) => part[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();
}

export function AnimatedGrid({
  children,
  columns = 3,
}: {
  children: ReactNode;
  columns?: 2 | 3 | 4;
}) {
  const variants = useMotionVariants(stagger());
  return (
    <motion.div
      initial="hidden"
      animate="visible"
      variants={variants}
      className={cn(
        "grid gap-4",
        columns === 2 && "sm:grid-cols-2",
        columns === 3 && "sm:grid-cols-2 xl:grid-cols-3",
        columns === 4 && "sm:grid-cols-2 xl:grid-cols-4",
      )}
    >
      {children}
    </motion.div>
  );
}

function Item({ children, className }: { children: ReactNode; className?: string }) {
  const variants = useMotionVariants(fadeUp);
  return (
    <motion.div variants={variants} className={className}>
      {children}
    </motion.div>
  );
}

export function TalentCard({ provider, compact }: { provider: Provider; compact?: boolean }) {
  const { locale } = useI18n();
  const name = locale === "ar" ? provider.nameAr : provider.name;
  const headline = locale === "ar" ? provider.headlineAr : provider.headline;

  return (
    <Item>
      <Panel interactive className="flex h-full flex-col gap-4">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-start gap-3">
            <Avatar className="size-11">
              <AvatarFallback className="bg-primary text-primary-foreground">
                {initials(provider.name)}
              </AvatarFallback>
            </Avatar>
            <div className="space-y-1">
              <p className="font-semibold leading-tight">{name}</p>
              <p className="text-sm text-muted-foreground">{headline}</p>
              <div className="flex flex-wrap items-center gap-2 pt-1">
                <ProviderBadge type={provider.type} />
                <VerificationBadge level={provider.verification} />
              </div>
            </div>
          </div>
          <MatchScore score={provider.matchScore} />
        </div>

        {!compact ? (
          <>
            <div className="flex flex-wrap gap-1.5">
              {provider.skills.slice(0, 4).map((skill) => (
                <Badge key={skill} variant="secondary" className="font-normal">
                  {skill}
                </Badge>
              ))}
            </div>
            <MatchExplanation reasons={provider.matchReasons.slice(0, 2)} />
            <div className="flex flex-wrap gap-1.5">
              {provider.outcomes.map((o) => (
                <OutcomeBadge key={o} label={o} />
              ))}
            </div>
          </>
        ) : null}

        <div className="mt-auto space-y-3 border-t border-border pt-4">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted-foreground">
            <span className="inline-flex items-center gap-1">
              <MapPin className="size-3.5" aria-hidden />
              {provider.location}
            </span>
            <Rating value={provider.rating} count={provider.reviewCount} />
          </div>
          <CapacityIndicator pct={provider.capacityPct} />
          <div className="flex items-center justify-between gap-3">
            <div>
              <PriceDisplay price={provider.hourlyRate ?? provider.startingPrice} suffix={provider.hourlyRate ? "/hr" : "start"} />
              <div className="pt-1">
                <AvailabilityIndicator status={provider.availability} />
              </div>
            </div>
            <Button size="sm">
              View profile
              <ArrowRight className="size-4 rtl:-scale-x-100" aria-hidden />
            </Button>
          </div>
        </div>
      </Panel>
    </Item>
  );
}

export function ServiceCard({ service }: { service: Service }) {
  const { locale } = useI18n();
  return (
    <Item>
      <Panel interactive className="flex h-full flex-col gap-3">
        <div className="flex items-start justify-between gap-2">
          <Badge variant="secondary">{service.category}</Badge>
          <EngagementBadge type={service.engagementType} />
        </div>
        <div className="space-y-1">
          <p className="font-semibold">{locale === "ar" ? service.titleAr : service.title}</p>
          <p className="text-sm text-muted-foreground">{service.summary}</p>
        </div>
        <OutcomeBadge label={service.outcome} />
        <div className="mt-auto flex items-center justify-between border-t border-border pt-4">
          <PriceDisplay price={service.price} />
          <span className="inline-flex items-center gap-1 text-xs text-muted-foreground">
            <Clock className="size-3.5" aria-hidden />
            {service.deliveryDays} days
          </span>
        </div>
      </Panel>
    </Item>
  );
}

export function SolutionCard({ solution }: { solution: Solution }) {
  const { locale } = useI18n();
  return (
    <Item>
      <Panel variant="brand" interactive className="flex h-full flex-col gap-3">
        <p className="text-xs font-medium uppercase tracking-[0.08em] text-primary">
          {solution.category}
        </p>
        <p className="text-lg font-semibold">{locale === "ar" ? solution.titleAr : solution.title}</p>
        <p className="text-sm text-muted-foreground">
          <span className="font-medium text-foreground">Problem: </span>
          {solution.problem}
        </p>
        <OutcomeBadge label={solution.outcome} />
        <ul className="space-y-1 text-xs text-muted-foreground">
          {solution.includedRoles.map((role) => (
            <li key={role} className="flex items-center gap-2">
              <Users className="size-3.5" aria-hidden />
              {role}
            </li>
          ))}
        </ul>
        <div className="mt-auto flex items-center justify-between border-t border-primary/20 pt-4">
          <PriceDisplay price={solution.priceFrom} suffix="from" />
          <span className="text-xs text-muted-foreground">{solution.durationWeeks} weeks</span>
        </div>
      </Panel>
    </Item>
  );
}

export function TeamCard({ team }: { team: Team }) {
  return (
    <Item>
      <Panel interactive className="flex h-full flex-col gap-3">
        <div className="flex items-center justify-between">
          <p className="font-semibold">{team.name}</p>
          <Rating value={team.rating} />
        </div>
        <p className="text-sm text-muted-foreground">{team.focus}</p>
        <div className="flex -space-x-2 rtl:space-x-reverse">
          {team.memberAvatars.map((m) => (
            <Avatar key={m} className="size-8 ring-2 ring-card">
              <AvatarFallback className="text-[11px]">{m}</AvatarFallback>
            </Avatar>
          ))}
        </div>
        <div className="mt-auto flex items-center justify-between border-t border-border pt-4">
          <PriceDisplay price={team.startingPrice} suffix="from" />
          <AvailabilityIndicator status={team.availability} />
        </div>
      </Panel>
    </Item>
  );
}

export function ProofOfWorkCard({ proof }: { proof: ProofOfWork }) {
  const { formatDate } = useI18n();
  return (
    <Item>
      <Panel className="space-y-2">
        <div className="flex items-center justify-between gap-2">
          <p className="font-medium">{proof.title}</p>
          <Badge variant="outline" className="gap-1 border-success/30 bg-success/10 text-success">
            <ShieldCheck className="size-3" aria-hidden />
            Verified
          </Badge>
        </div>
        <p className="text-sm text-muted-foreground">{proof.metric}</p>
        <p className="text-xl font-semibold tracking-[-0.02em] text-primary">{proof.metricValue}</p>
        <p className="text-xs text-muted-foreground">
          {proof.verifiedBy} · {formatDate(proof.at)}
        </p>
      </Panel>
    </Item>
  );
}

export function ReviewCard({ review }: { review: Review }) {
  const { formatDate } = useI18n();
  return (
    <Item>
      <Panel className="space-y-2">
        <div className="flex items-center justify-between gap-2">
          <div>
            <p className="text-sm font-medium">{review.author}</p>
            <p className="text-xs text-muted-foreground">{review.role}</p>
          </div>
          <Rating value={review.rating} />
        </div>
        <p className="text-sm text-muted-foreground">{review.body}</p>
        <div className="flex items-center justify-between text-xs text-muted-foreground">
          <span>{formatDate(review.at)}</span>
          {review.outcomeVerified ? <OutcomeBadge label="Outcome verified" /> : null}
        </div>
      </Panel>
    </Item>
  );
}
