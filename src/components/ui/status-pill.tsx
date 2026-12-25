import { AlertTriangle, Clock, EyeOff, type LucideIcon } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";

import { TONE_CLASS, statusTone } from "./status-tone";

/** Service moderation states: own tone, icon and an English + Arabic label, so colour is not the only cue. */
const MODERATION_PILLS: Record<string, { en: string; ar: string; tone: string; icon: LucideIcon }> = {
  review: { en: "In review", ar: "قيد المراجعة", tone: "border-info/40 text-info", icon: Clock },
  rejected: { en: "Rejected", ar: "مرفوض", tone: "border-error/40 text-error", icon: AlertTriangle },
  hidden: { en: "Hidden", ar: "مخفي", tone: "border-border text-muted-foreground", icon: EyeOff },
};

/** The one status pill for every area. Other kits re-export it; do not copy it. */
export function StatusPill({ status }: { status: string }) {
  const { locale, tr } = useI18n();
  const mod = MODERATION_PILLS[status];
  if (mod) {
    const Icon = mod.icon;
    return (
      <Badge variant="outline" className={cn("gap-1", mod.tone)}>
        <Icon className="size-3" aria-hidden />
        {locale === "en" ? (
          <>
            <span lang="en" dir="ltr">
              {mod.en}
            </span>
            <span aria-hidden>·</span>
          </>
        ) : null}
        <span lang="ar" dir="rtl">
          {mod.ar}
        </span>
      </Badge>
    );
  }
  return (
    <Badge variant="outline" className={cn("capitalize", TONE_CLASS[statusTone(status)])}>
      {tr(status.replace(/_/g, " "))}
    </Badge>
  );
}
