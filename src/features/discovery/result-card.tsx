import type { ReactNode } from "react";
import { Link } from "@tanstack/react-router";
import { slugForItem } from "@/lib/slug";
import { Bookmark, BookmarkCheck, Clock, GitCompareArrows, MapPin, Users } from "lucide-react";

import {
  AvailabilityIndicator,
  CapacityIndicator,
  EngagementBadge,
  MatchExplanation,
  MatchScore,
  OutcomeBadge,
  PriceDisplay,
  ProviderBadge,
  Rating,
  VerificationBadge,
} from "@/design-system/primitives";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { PromotedBadge } from "@/components/marketplace/promoted-badge";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";
import { useDiscoveryStore } from "@/stores/discovery-store";
import type { DiscoveryItem, ResultView } from "@/types/discovery";
import { useTr } from "@/i18n/provider";

const ctaFor: Record<DiscoveryItem["kind"], string> = {
  talent: "View profile",
  service: "View packages",
  solution: "See the plan",
  team: "Meet the team",
  expert: "Book a consultation",
};

function ItemActions({ item }: { item: DiscoveryItem }) {
  const tr = useTr();
  const saved = useDiscoveryStore((s) => s.saved.some((entry) => entry.id === item.id));
  const comparing = useDiscoveryStore((s) => s.compare.some((entry) => entry.id === item.id));
  const toggleSave = useDiscoveryStore((s) => s.toggleSave);
  const toggleCompare = useDiscoveryStore((s) => s.toggleCompare);

  return (
    <div className="flex items-center gap-1">
      <Button
        type="button"
        size="icon"
        variant="ghost"
        aria-pressed={saved}
        aria-label={saved ? `${tr("Remove")} ${item.title} ${tr("from saved")}` : `${tr("Save")} ${item.title}`}
        onClick={() => toggleSave(item)}
      >
        {saved ? (
          <BookmarkCheck className="size-4 text-primary" aria-hidden />
        ) : (
          <Bookmark className="size-4" aria-hidden />
        )}
      </Button>
      <Button
        type="button"
        size="icon"
        variant="ghost"
        aria-pressed={comparing}
        aria-label={
          comparing ? `${tr("Remove")} ${item.title} ${tr("from compare")}` : `${tr("Add")} ${item.title} ${tr("to compare")}`
        }
        onClick={() => toggleCompare(item)}
      >
        <GitCompareArrows className={cn("size-4", comparing && "text-primary")} aria-hidden />
      </Button>
    </div>
  );
}

function KindDetail({ item }: { item: DiscoveryItem }) {
  const tr = useTr();
  if (item.talent) {
    return (
      <div className="space-y-2 text-xs text-muted-foreground">
        <div className="flex flex-wrap items-center gap-3">
          <span className="inline-flex items-center gap-1">
            <MapPin className="size-3.5" aria-hidden />
            {item.facets.location}
          </span>
          <span>{item.facets.experienceYears}{" "}{tr("yrs")}</span>
          <span>{item.talent.completedProjects}{" "}{tr("projects")}</span>
          <span>{item.facets.languages.join(", ")}</span>
        </div>
        <CapacityIndicator pct={item.talent.capacityPct} />
      </div>
    );
  }
  if (item.service) {
    return (
      <div className="space-y-2">
        <div className="flex flex-wrap gap-1.5">
          {item.service.packages.map((pkg) => (
            <Badge key={pkg.name} variant="secondary" className="text-[11px]">
              {tr(pkg.name)} · {pkg.deliveryDays}d
            </Badge>
          ))}
        </div>
        <DeliveryBadge days={item.service.fastestDeliveryDays ?? item.facets.deliveryDays} />
      </div>
    );
  }
  if (item.solution) {
    return (
      <div className="space-y-2 text-xs text-muted-foreground">
        <p className="text-foreground">{tr("Problem")}{": "}{item.solution.problem}</p>
        <div className="flex flex-wrap gap-1.5">
          {item.solution.capabilities.slice(0, 4).map((cap) => (
            <Badge key={cap} variant="outline" className="text-[11px]">
              {tr(cap)}
            </Badge>
          ))}
        </div>
        <p>
          {item.solution.teamRoles.join(" · ")} · {item.solution.timelineWeeks}{" "}{tr("weeks")}{" ·"}{" "}
          {tr("risk")}{": "}{tr(item.solution.risk)}
        </p>
      </div>
    );
  }
  if (item.team) {
    return (
      <div className="space-y-2 text-xs text-muted-foreground">
        <div className="flex items-center gap-2">
          <span className="inline-flex items-center gap-1">
            <Users className="size-3.5" aria-hidden />
            {item.facets.teamSize}{" "}{tr("people")}
          </span>
          <div className="flex -space-x-2 rtl:space-x-reverse">
            {item.team.members.slice(0, 5).map((member, index) => (
              <Avatar key={`${member.initials}-${index}`} className="size-6 border border-card">
                <AvatarFallback className="text-[10px]">{member.initials}</AvatarFallback>
              </Avatar>
            ))}
          </div>
        </div>
        <p>{item.team.members.map((m) => m.role).join(" · ")}</p>
        <CapacityIndicator pct={item.team.capacityPct} />
        <p>{tr("Past work")}{": "}{item.team.pastWork.join(", ")}</p>
      </div>
    );
  }
  if (item.expert) {
    return (
      <div className="space-y-1 text-xs text-muted-foreground">
        <p className="text-foreground">{item.expert.specialty}</p>
        <p>
          {item.facets.experienceYears}{" "}{tr("years")}{" · "}{item.expert.responseTime}
        </p>
      </div>
    );
  }
  return null;
}

export function DiscoveryResultCard({ item, view }: { item: DiscoveryItem; view: ResultView }) {
  const tr = useTr();
  if (view === "compact") {
    return (
      <Card className="flex items-center gap-3 border-border px-4 py-3 shadow-none">
        <Avatar className="size-9">
          <AvatarFallback className="text-xs">{item.initials}</AvatarFallback>
        </Avatar>
        <div className="min-w-0 flex-1">
          <p className="flex items-center gap-2 truncate text-sm font-medium">
            {tr(item.title)}
            {item.promoted ? <PromotedBadge /> : null}
          </p>
          <p className="truncate text-xs text-muted-foreground">{tr(item.subtitle)}</p>
        </div>
        <div className="hidden items-center gap-3 sm:flex">
          <Rating value={item.rating} count={item.reviewCount} />
          <PriceDisplay price={item.price} suffix={item.priceSuffix} size="sm" />
          <MatchScore score={item.matchScore} size="sm" />
        </div>
        <ItemActions item={item} />
      </Card>
    );
  }

  return (
    <article
      className={cn(
        "group flex flex-col gap-4 rounded-lg border border-border bg-card p-5 transition-shadow hover:shadow-lg",
        view === "list" && "sm:flex-row sm:items-start",
      )}
    >
      <div className={cn("flex flex-1 flex-col gap-4", view === "list" && "sm:pe-6")}>
        <div className="flex items-start gap-3">
          <Avatar className="size-11">
            <AvatarFallback className="text-sm">{item.initials}</AvatarFallback>
          </Avatar>
          <div className="min-w-0 flex-1">
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <h3 className="truncate text-base font-semibold tracking-[-0.01em]">
                  {tr(item.title)}
                </h3>
                <p className="line-clamp-2 text-sm text-muted-foreground">{tr(item.subtitle)}</p>
              </div>
              <ItemActions item={item} />
            </div>
            <div className="mt-2 flex flex-wrap items-center gap-2">
              {item.promoted ? <PromotedBadge /> : null}
              <VerificationBadge level={item.facets.verification} />
              {item.talent ? <ProviderBadge type={item.talent.providerType} /> : null}
              <Rating value={item.rating} count={item.reviewCount} />
              <AvailabilityIndicator status={item.facets.availability} />
            </div>
          </div>
        </div>

        <div className={cn("flex flex-wrap gap-1.5", item.solution && "hidden")}>
          {item.facets.skills.slice(0, 4).map((skill) => (
            <Badge key={skill} variant="secondary" className="text-[11px]">
              {tr(skill)}
            </Badge>
          ))}
        </div>

        <KindDetail item={item} />

        <div className="flex flex-wrap gap-1.5">
          {item.facets.engagementTypes.slice(0, 2).map((type) => (
            <EngagementBadge key={type} type={type} />
          ))}
          <OutcomeBadge label={item.compare.outcome} />
        </div>
      </div>

      <div
        className={cn(
          "flex flex-col gap-3 border-t border-border pt-4",
          view === "list" && "sm:w-64 sm:border-s sm:border-t-0 sm:ps-6 sm:pt-0",
        )}
      >
        <div className="flex items-center justify-between gap-3">
          <MatchScore score={item.matchScore} />
          <PriceDisplay price={item.price} suffix={item.priceSuffix} />
        </div>
        <MatchExplanation reasons={item.matchReasons.slice(0, 3).map((r) => r.label)} />
        <DetailLink item={item} label={tr(ctaFor[item.kind])} />
      </div>
    </article>
  );
}

function DetailLink({ item, label }: { item: DiscoveryItem; label: string }) {
  const tr = useTr();
  const slug = slugForItem(item);
  const button = (child: ReactNode) => (
    <Button asChild className="w-full">
      {child}
    </Button>
  );
  switch (item.kind) {
    case "talent":
      return button(
        <Link to="/talent/$username" params={{ username: slug }}>
          {tr(label)}
        </Link>,
      );
    case "service":
      return button(
        <Link to="/services/$slug" params={{ slug }}>
          {tr(label)}
        </Link>,
      );
    case "solution":
      return button(
        <Link to="/solutions/$slug" params={{ slug }}>
          {tr(label)}
        </Link>,
      );
    case "team":
      return button(
        <Link to="/teams/$teamId" params={{ teamId: slug }}>
          {tr(label)}
        </Link>,
      );
    case "expert":
      return button(
        <Link to="/experts/$expertId" params={{ expertId: slug }}>
          {tr(label)}
        </Link>,
      );
  }
}

/** Fastest delivery from the service's own packages. 24h and 48h get a badge (Quick Services). */
function DeliveryBadge({ days }: { days: number | null | undefined }) {
  const { tr, formatNumber } = useI18n();
  if (!days) return null;
  if (days <= 2) {
    return (
      <Badge className="gap-1 text-[11px]">
        <Clock className="size-3.5" aria-hidden />
        {days === 1 ? tr("Delivery in 24 hours") : tr("Delivery in 48 hours")}
      </Badge>
    );
  }
  return (
    <p className="inline-flex items-center gap-1 text-xs text-muted-foreground">
      <Clock className="size-3.5" aria-hidden />
      {tr("Fastest delivery")}: {formatNumber(days)} {tr("days")}
    </p>
  );
}
