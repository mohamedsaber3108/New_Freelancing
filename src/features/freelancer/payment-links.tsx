/** Payment links for clients who have no USAM account (Spec 06 requirement 8, wired here). */
import { Copy } from "lucide-react";
import { useState } from "react";

import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Panel } from "@/design-system/primitives";
import { Section } from "@/features/freelancer/kit";
import { useCreatePaymentLink, usePaymentLinks } from "@/hooks/use-freelancer";
import { useI18n } from "@/i18n/provider";
import { toApiError } from "@/services/api-client";

export function PaymentLinksPanel() {
  const { tr, formatMoney } = useI18n();
  const links = usePaymentLinks();
  const create = useCreatePaymentLink();
  const [title, setTitle] = useState("");
  const [amount, setAmount] = useState("");
  const [email, setEmail] = useState("");
  const [description, setDescription] = useState("");
  const [copied, setCopied] = useState<string | null>(null);

  const urlFor = (token: string) => `${window.location.origin}/pay/${token}`;
  const copy = async (token: string) => {
    try {
      await navigator.clipboard.writeText(urlFor(token));
      setCopied(token);
    } catch {
      setCopied(null);
    }
  };

  return (
    <Section
      title={tr("Payment links")}
      description={tr("Ask a client who has no account to pay. The amount is fixed when you create the link.")}
    >
      <Panel className="space-y-4">
        <form
          className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4"
          onSubmit={(event) => {
            event.preventDefault();
            create.mutate(
              {
                title: title.trim(),
                amount,
                ...(description.trim() ? { description: description.trim() } : {}),
                ...(email.trim() ? { clientEmail: email.trim() } : {}),
              },
              {
                onSuccess: () => {
                  setTitle("");
                  setAmount("");
                  setEmail("");
                  setDescription("");
                },
              },
            );
          }}
        >
          <div className="space-y-1.5">
            <Label htmlFor="paylink-title">{tr("What is it for?")}</Label>
            <Input id="paylink-title" value={title} maxLength={200} onChange={(e) => setTitle(e.target.value)} required />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="paylink-amount">{tr("Amount")}</Label>
            <Input
              id="paylink-amount"
              type="number"
              min={0.01}
              step="0.01"
              inputMode="decimal"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              required
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="paylink-email">{tr("Client email (optional)")}</Label>
            <Input id="paylink-email" type="email" dir="ltr" value={email} onChange={(e) => setEmail(e.target.value)} />
          </div>
          <div className="flex items-end">
            <Button type="submit" size="sm" disabled={create.isPending || !title.trim() || Number(amount) <= 0}>
              {create.isPending ? tr("Creating…") : tr("Create link")}
            </Button>
          </div>
          <div className="space-y-1.5 sm:col-span-2 lg:col-span-4">
            <Label htmlFor="paylink-desc">{tr("Description (optional)")}</Label>
            <Textarea id="paylink-desc" rows={2} maxLength={500} value={description} onChange={(e) => setDescription(e.target.value)} />
          </div>
        </form>
        {create.isError ? (
          <p role="alert" className="text-sm text-error">
            {toApiError(create.error).message}
          </p>
        ) : null}

        <AsyncState
          query={links}
          skeleton={<GridSkeleton count={1} />}
          isEmpty={(d) => d.results.length === 0}
          empty={<p className="text-sm text-muted-foreground">{tr("You have not created any payment links.")}</p>}
        >
          {(data) => (
            <ul className="divide-y divide-border">
              {data.results.map((link) => (
                <li key={link.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                  <div className="min-w-0">
                    <p className="truncate font-medium">{tr(link.title)}</p>
                    <p className="truncate text-xs text-muted-foreground" dir="ltr">
                      {urlFor(link.token)}
                    </p>
                  </div>
                  <span className="font-medium">
                    <bdi>{formatMoney(Number(link.amount), link.currency)}</bdi>
                  </span>
                  <Badge variant="outline" className="capitalize">
                    {tr(link.status.charAt(0).toUpperCase() + link.status.slice(1))}
                  </Badge>
                  <Button size="sm" variant="outline" onClick={() => void copy(link.token)}>
                    <Copy className="size-4" aria-hidden />
                    {copied === link.token ? tr("Copied") : tr("Copy link")}
                  </Button>
                </li>
              ))}
            </ul>
          )}
        </AsyncState>
      </Panel>
    </Section>
  );
}
