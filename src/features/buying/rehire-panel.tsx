/**
 * Rehire and retainer shortcuts on a finished contract (Spec 11 task 8). Each makes a DRAFT
 * contract through the Spec 08 contract service; nothing is charged by the click. Shown only to
 * the client of a contract whose project was accepted.
 */
import { useMutation } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Panel } from "@/design-system/primitives";
import { buyingFor } from "@/i18n/buying";
import { useI18n } from "@/i18n/provider";
import { toApiError } from "@/services/api-client";
import { buyingService } from "@/services/buying";

import { canRehire, validWeeklyHours } from "./buying-logic";

export function RehirePanel({
  contractId,
  myRole,
  completedProject,
}: {
  contractId: string;
  myRole: string | null;
  completedProject: boolean | undefined;
}) {
  const { locale } = useI18n();
  const b = buyingFor(locale);
  const [hours, setHours] = useState("10");
  const rehire = useMutation({ mutationFn: () => buyingService.rehire(contractId) });
  const retainer = useMutation({ mutationFn: () => buyingService.retainer(contractId, Number(hours)) });
  if (!canRehire({ myRole, completedProject })) return null;
  const made = rehire.data ?? retainer.data;
  const error = rehire.error ?? retainer.error;
  return (
    <Panel className="space-y-3" data-testid="rehire-panel">
      <h3 className="font-semibold">{b.rhTitle}</h3>
      <p className="text-sm text-muted-foreground">{b.rhLead}</p>
      <div className="flex flex-wrap items-end gap-3">
        <Button size="sm" disabled={rehire.isPending} onClick={() => rehire.mutate()}>
          {b.rhRehire}
        </Button>
        <div className="space-y-1.5">
          <Label htmlFor="rh-hours">{b.rhHours}</Label>
          <Input id="rh-hours" dir="ltr" inputMode="numeric" value={hours} onChange={(e) => setHours(e.target.value)} className="w-24" />
        </div>
        <Button size="sm" variant="outline" disabled={!validWeeklyHours(hours) || retainer.isPending} onClick={() => retainer.mutate()}>
          {b.rhRetainer}
        </Button>
      </div>
      <p className="text-xs text-muted-foreground">{b.rhRetainerNote}</p>
      {made ? (
        <p role="status" className="text-sm">
          {b.rhDraft}.{" "}
          <Link to="/contracts/$contractId" params={{ contractId: made.id }} className="underline">
            {b.rhOpen}
          </Link>
        </p>
      ) : null}
      {error ? (
        <p role="alert" className="text-sm text-destructive">
          {toApiError(error).message || b.failed}
        </p>
      ) : null}
    </Panel>
  );
}
