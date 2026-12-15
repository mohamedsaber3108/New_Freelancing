import { Megaphone } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { useI18n } from "@/i18n/provider";

/**
 * Marks a paid placement (Freelancer Pro boost). Shown on every boosted result, in both
 * languages, so a boosted card can never pass as an organic one.
 */
export function PromotedBadge() {
  const { tr } = useI18n();
  return (
    <Badge
      variant="outline"
      className="gap-1"
      data-testid="promoted-badge"
      title={tr("Paid placement. This provider subscribes to Freelancer Pro.")}
    >
      <Megaphone className="size-3" aria-hidden />
      {tr("Promoted")}
    </Badge>
  );
}
