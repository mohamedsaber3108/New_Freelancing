/** Custom offer inside a conversation: the provider sends it, the other member answers it. */
import { Link } from "@tanstack/react-router";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { useEngagementMutation } from "@/hooks/use-engagement";
import { useI18n } from "@/i18n/provider";
import { wsFor } from "@/i18n/workspace";
import { engagementService } from "@/services/engagement";
import { useAuthStore } from "@/stores/auth-store";
import type { OfferPayload } from "@/types/platform";

export function OfferCard({ messageId, offer, mine }: { messageId: string; offer: OfferPayload; mine: boolean }) {
  const { tr, locale } = useI18n();
  const w = wsFor(locale);
  const [status, setStatus] = useState(offer.status);
  const [contractId, setContractId] = useState(offer.contractId);
  const accept = useEngagementMutation(() => engagementService.acceptOffer(messageId));
  const decline = useEngagementMutation(() => engagementService.declineOffer(messageId));
  const busy = accept.isPending || decline.isPending;
  const label = status === "open" ? w.offerOpen : status === "accepted" ? w.offerAccepted : w.offerDeclined;
  return (
    <div className="mt-3 space-y-2 rounded-lg border border-border p-3 text-sm" role="group" aria-label={w.offer}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-semibold">
          {w.offer}: {tr(offer.title)}
        </p>
        <Badge variant="outline">{tr(label)}</Badge>
      </div>
      <p className="text-muted-foreground">{offer.scope}</p>
      <ul className="list-disc ps-5">
        {offer.milestones.map((m) => (
          <li key={m.name}>
            {m.name}: {m.amount} {offer.currency}
          </li>
        ))}
      </ul>
      <p>
        {w.offerTotal}: <strong>{offer.total} {offer.currency}</strong> · {w.offerDays}: {offer.deliveryDays} · {w.offerRevisions}: {offer.revisions}
      </p>
      {status === "open" && !mine ? (
        <div className="flex gap-2">
          <Button
            size="sm"
            disabled={busy}
            onClick={() =>
              accept.mutate(undefined, {
                onSuccess: (r) => {
                  setStatus("accepted");
                  setContractId(r.contract.id);
                },
              })
            }
          >
            {w.accept}
          </Button>
          <Button size="sm" variant="outline" disabled={busy} onClick={() => decline.mutate(undefined, { onSuccess: () => setStatus("declined") })}>
            {w.decline}
          </Button>
        </div>
      ) : null}
      {status === "accepted" && contractId ? (
        <p role="status">
          {w.offerAcceptedNext}{" "}
          <Link to="/contracts/$contractId" params={{ contractId }} className="underline">
            {w.openContract}
          </Link>
        </p>
      ) : null}
      {accept.isError || decline.isError ? (
        <p role="alert" className="text-destructive">
          {w.failed}
        </p>
      ) : null}
    </div>
  );
}

/** Shown to freelancers only. The server checks the role again. */
export function SendOfferForm({ conversationId }: { conversationId: string }) {
  const { locale } = useI18n();
  const w = wsFor(locale);
  const isFreelancer = useAuthStore((s) => s.user?.role === "freelancer");
  const [open, setOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [scope, setScope] = useState("");
  const [name, setName] = useState("");
  const [amount, setAmount] = useState("");
  const [currency, setCurrency] = useState("EGP");
  const [days, setDays] = useState("14");
  const [revisions, setRevisions] = useState("2");
  const send = useEngagementMutation(() =>
    engagementService.sendOffer(conversationId, {
      title: title.trim(),
      scope: scope.trim(),
      milestones: [{ name: name.trim(), amount, days: Number(days) }],
      currency: currency.trim().toUpperCase(),
      delivery_days: Number(days),
      revisions: Number(revisions),
    }),
  );
  if (!isFreelancer) return null;
  if (!open) {
    return (
      <Button size="sm" variant="outline" onClick={() => setOpen(true)}>
        {w.sendOffer}
      </Button>
    );
  }
  return (
    <form
      className="space-y-2 rounded-lg border border-border p-3"
      onSubmit={(e) => {
        e.preventDefault();
        send.mutate(undefined, { onSuccess: () => setOpen(false) });
      }}
    >
      <h4 className="text-sm font-semibold">{w.sendOffer}</h4>
      <Input aria-label={w.offerTitle} placeholder={w.offerTitle} value={title} maxLength={200} required onChange={(e) => setTitle(e.target.value)} />
      <Textarea aria-label={w.offerScope} placeholder={w.offerScope} value={scope} maxLength={4000} required onChange={(e) => setScope(e.target.value)} />
      <div className="grid gap-2 sm:grid-cols-3">
        <Input aria-label={w.offerMilestoneName} placeholder={w.offerMilestoneName} value={name} maxLength={200} required onChange={(e) => setName(e.target.value)} />
        <Input aria-label={w.offerMilestoneAmount} placeholder={w.offerMilestoneAmount} value={amount} inputMode="decimal" pattern="[0-9]+(\.[0-9]{1,2})?" required onChange={(e) => setAmount(e.target.value)} />
        <Input aria-label={w.offerCurrency} value={currency} maxLength={3} required onChange={(e) => setCurrency(e.target.value)} />
        <Input aria-label={w.offerDays} type="number" min={1} max={730} value={days} required onChange={(e) => setDays(e.target.value)} />
        <Input aria-label={w.offerRevisions} type="number" min={0} max={20} value={revisions} required onChange={(e) => setRevisions(e.target.value)} />
      </div>
      <div className="flex gap-2">
        <Button type="submit" size="sm" disabled={send.isPending}>
          {send.isPending ? w.working : w.send}
        </Button>
        <Button type="button" size="sm" variant="ghost" onClick={() => setOpen(false)}>
          {w.cancel}
        </Button>
      </div>
      {send.isError ? (
        <p role="alert" className="text-sm text-destructive">
          {w.failed}
        </p>
      ) : null}
    </form>
  );
}
