/** Shows the project the visitor just funded through discovery → checkout, linked to its workspace. */
import { Link } from "@tanstack/react-router";

import { Button } from "@/components/ui/button";
import { Panel, Text } from "@/design-system/primitives";
import { useEngagementStore } from "@/stores/engagement-store";
import { useTr } from "@/i18n/provider";

export function FundedProjectPanel() {
  const tr = useTr();
  const funding = useEngagementStore((state) => state.funding);
  if (!funding) return null;

  return (
    <Panel className="flex flex-wrap items-center justify-between gap-4">
      <div className="space-y-1">
        <Text token="label" className="text-muted-foreground">
          {tr("Funded from your last brief")}
        </Text>
        <p className="text-sm font-semibold">
          {funding.engagement} · {funding.providerName}
        </p>
        <p className="text-xs text-muted-foreground">
          {funding.projectId}{" · "}{tr("first milestone")}{": "}{funding.firstMilestone}
        </p>
      </div>
      <Button asChild size="sm">
        <Link to="/client/projects/$id" params={{ id: funding.projectId }}>
          {tr("Open workspace")}
        </Link>
      </Button>
    </Panel>
  );
}
