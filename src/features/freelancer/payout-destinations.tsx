/**
 * Payout accounts of a freelancer (Spec 06 task 7, req 4): list, add, and switch to a new account
 * once its hold is over. Adding and switching ask for the password again (step-up, handled by the
 * transport). The hold length comes from the server; this screen never shows a fixed number of hours.
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Panel } from "@/design-system/primitives";
import { useI18n } from "@/i18n/provider";
import { toApiError } from "@/services/api-client";
import { paymentService } from "@/services";

import { Section } from "./kit";
import {
  addBody,
  destinationStatus,
  holdHoursLeft,
  validateDestination,
  type PayoutDestination,
} from "./payout-destinations-logic";

const KEY = ["finance", "payout-destinations"] as const;
const selectClass =
  "h-9 rounded-md border border-input bg-background px-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring";

export function PayoutDestinationsView({ now = Date.now() }: { now?: number }) {
  const { tr, formatDate } = useI18n();
  const qc = useQueryClient();
  const list = useQuery({ queryKey: KEY, queryFn: paymentService.payoutDestinations });
  const add = useMutation({
    mutationFn: paymentService.addPayoutDestination,
    onSuccess: () => void qc.invalidateQueries({ queryKey: KEY }),
  });
  const confirm = useMutation({
    mutationFn: paymentService.confirmPayoutDestination,
    onSuccess: () => void qc.invalidateQueries({ queryKey: KEY }),
  });
  const [kind, setKind] = useState("bank");
  const [reference, setReference] = useState("");
  const [label, setLabel] = useState("");
  const [touched, setTouched] = useState(false);

  const errors = validateDestination({ kind, reference, label });
  const failure = add.error ?? confirm.error;

  const submit = () => {
    setTouched(true);
    if (errors.length > 0) return;
    add.mutate(addBody({ kind, reference, label }), {
      onSuccess: () => {
        setReference("");
        setLabel("");
        setTouched(false);
      },
    });
  };

  const rows: PayoutDestination[] = list.data?.results ?? [];

  return (
    <Section
      title={tr("Payout accounts")}
      description={tr(
        "Where we send your money. A new account is held before it can be used, so someone with your login cannot redirect your payouts.",
      )}
    >
      <div className="grid gap-4" data-testid="payout-destinations">
        {list.isPending ? (
          <p className="text-sm text-muted-foreground">{tr("Loading your payout accounts")}</p>
        ) : list.isError ? (
          <p role="alert" className="text-sm text-error">
            {tr("Could not load your payout accounts.")}
          </p>
        ) : rows.length === 0 ? (
          <Panel className="text-sm text-muted-foreground">
            {tr("No payout account yet. Add one to be paid.")}
          </Panel>
        ) : (
          <ul className="grid gap-3">
            {rows.map((d) => {
              const status = destinationStatus(d, now);
              return (
                <li key={d.id}>
                  <Panel className="flex flex-wrap items-center justify-between gap-3">
                    <div className="space-y-1">
                      <p className="text-sm font-medium">
                        {d.kind === "wallet" ? tr("Mobile wallet") : tr("Bank account")}
                        {d.label ? <> · {tr(d.label)}</> : null}
                      </p>
                      <p className="text-sm text-muted-foreground">
                        <bdi dir="ltr">{d.mask}</bdi>
                      </p>
                      {status === "waiting" && d.cooldownUntil ? (
                        <p className="text-xs text-muted-foreground" role="status">
                          {tr("Held until")} <bdi>{formatDate(d.cooldownUntil)}</bdi> ·{" "}
                          <bdi>{holdHoursLeft(d.cooldownUntil, now)}</bdi> {tr("hours left")}
                        </p>
                      ) : null}
                    </div>
                    <div className="flex items-center gap-2">
                      {status === "active" ? <Badge>{tr("In use")}</Badge> : null}
                      {status === "waiting" ? <Badge variant="outline">{tr("On hold")}</Badge> : null}
                      {status === "ready" ? (
                        <Button
                          size="sm"
                          disabled={confirm.isPending}
                          onClick={() => confirm.mutate(d.id)}
                        >
                          {confirm.isPending ? tr("Working…") : tr("Switch payouts to this account")}
                        </Button>
                      ) : null}
                    </div>
                  </Panel>
                </li>
              );
            })}
          </ul>
        )}

        <Panel className="grid gap-3">
          <h3 className="text-sm font-semibold">{tr("Add a payout account")}</h3>
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="grid gap-1">
              <Label htmlFor="payout-kind">{tr("Type")}</Label>
              <select
                id="payout-kind"
                className={selectClass}
                value={kind}
                onChange={(e) => setKind(e.target.value)}
              >
                <option value="bank">{tr("Bank account")}</option>
                <option value="wallet">{tr("Mobile wallet")}</option>
              </select>
            </div>
            <div className="grid gap-1">
              <Label htmlFor="payout-reference">{tr("Account or wallet number")}</Label>
              <Input
                id="payout-reference"
                dir="ltr"
                autoComplete="off"
                value={reference}
                maxLength={255}
                aria-invalid={touched && errors.includes("reference")}
                onChange={(e) => setReference(e.target.value)}
              />
              {touched && errors.includes("reference") ? (
                <p role="alert" className="text-xs text-error">
                  {tr("Enter the full account or wallet number.")}
                </p>
              ) : null}
            </div>
            <div className="grid gap-1">
              <Label htmlFor="payout-label">{tr("Name for this account (optional)")}</Label>
              <Input id="payout-label" value={label} maxLength={120} onChange={(e) => setLabel(e.target.value)} />
            </div>
          </div>
          <p className="text-xs text-muted-foreground">
            {tr("You will be asked for your password. The new account is used only after the hold ends.")}
          </p>
          <div>
            <Button size="sm" disabled={add.isPending} onClick={submit}>
              {add.isPending ? tr("Working…") : tr("Add account")}
            </Button>
          </div>
          {add.isSuccess ? (
            <p role="status" className="text-sm text-muted-foreground">
              {tr("Account added. It is on hold. Come back here when the hold ends to switch to it.")}
            </p>
          ) : null}
          {failure ? (
            <p role="alert" className="text-sm text-error">
              {toApiError(failure).message}
            </p>
          ) : null}
        </Panel>
      </div>
    </Section>
  );
}
