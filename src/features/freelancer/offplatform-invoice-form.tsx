/** Invoice a client who has no USAM account (Spec 10 task 9). The server makes the payment link. */
import { Copy } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Panel } from "@/design-system/primitives";
import { Section } from "@/features/freelancer/kit";
import {
  type InvoiceDraft,
  type InvoiceField,
  FIELD_MESSAGES,
  emptyDraft,
  invoiceBody,
  serverFieldErrors,
  validateDraft,
} from "@/features/freelancer/offplatform-invoice-logic";
import { useCreateOffPlatformInvoice } from "@/hooks/use-freelancer";
import { useI18n } from "@/i18n/provider";
import { toApiError } from "@/services/api-client";

export function OffPlatformInvoiceForm() {
  const { tr, formatMoney } = useI18n();
  const create = useCreateOffPlatformInvoice();
  const [draft, setDraft] = useState<InvoiceDraft>(emptyDraft);
  const [touched, setTouched] = useState(false);
  const [copied, setCopied] = useState(false);

  const invalid = touched ? validateDraft(draft) : [];
  const serverErrors = create.isError ? serverFieldErrors(toApiError(create.error).fieldErrors) : {};
  const set = (field: InvoiceField) => (value: string) => setDraft((d) => ({ ...d, [field]: value }));
  const fieldError = (field: InvoiceField) =>
    invalid.includes(field) ? tr(FIELD_MESSAGES[field]) : serverErrors[field];
  const errorProps = (field: InvoiceField) => {
    const message = fieldError(field);
    return message ? { "aria-invalid": true, "aria-describedby": `offinv-${field}-err` } : {};
  };
  const errorText = (field: InvoiceField) => {
    const message = fieldError(field);
    return message ? (
      <p id={`offinv-${field}-err`} className="text-xs text-error">
        {message}
      </p>
    ) : null;
  };

  const sent = create.isSuccess ? create.data : null;
  const payUrl = sent ? `${window.location.origin}/pay/${sent.link.token}` : "";
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(payUrl);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  };

  return (
    <Section
      title={tr("Invoice a client without an account")}
      description={tr("Write an invoice for someone who is not on USAM. They pay on a public page with the link you send them.")}
    >
      <Panel className="space-y-4">
        <form
          noValidate
          className="grid gap-3 sm:grid-cols-2"
          onSubmit={(event) => {
            event.preventDefault();
            setTouched(true);
            setCopied(false);
            if (validateDraft(draft).length > 0) return;
            create.mutate(invoiceBody(draft), { onSuccess: () => { setDraft(emptyDraft()); setTouched(false); } });
          }}
        >
          <div className="space-y-1.5">
            <Label htmlFor="offinv-clientName">{tr("Client name")}</Label>
            <Input id="offinv-clientName" value={draft.clientName} maxLength={120} onChange={(e) => set("clientName")(e.target.value)} {...errorProps("clientName")} />
            {errorText("clientName")}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="offinv-clientEmail">{tr("Client email (optional)")}</Label>
            <Input id="offinv-clientEmail" type="email" dir="ltr" value={draft.clientEmail} onChange={(e) => set("clientEmail")(e.target.value)} {...errorProps("clientEmail")} />
            {errorText("clientEmail")}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="offinv-title">{tr("What is it for?")}</Label>
            <Input id="offinv-title" value={draft.title} maxLength={200} onChange={(e) => set("title")(e.target.value)} {...errorProps("title")} />
            {errorText("title")}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="offinv-amount">{tr("Amount")}</Label>
            <Input id="offinv-amount" inputMode="decimal" dir="ltr" value={draft.amount} onChange={(e) => set("amount")(e.target.value)} {...errorProps("amount")} />
            {errorText("amount")}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="offinv-dueDate">{tr("Due date (optional)")}</Label>
            <Input id="offinv-dueDate" type="date" dir="ltr" value={draft.dueDate} onChange={(e) => set("dueDate")(e.target.value)} {...errorProps("dueDate")} />
            {errorText("dueDate")}
          </div>
          <div className="flex items-end">
            <Button type="submit" size="sm" disabled={create.isPending}>
              {create.isPending ? tr("Creating…") : tr("Create invoice")}
            </Button>
          </div>
          <div className="space-y-1.5 sm:col-span-2">
            <Label htmlFor="offinv-description">{tr("Description (optional)")}</Label>
            <Textarea id="offinv-description" rows={2} maxLength={500} value={draft.description} onChange={(e) => set("description")(e.target.value)} {...errorProps("description")} />
            {errorText("description")}
          </div>
        </form>

        {create.isError ? (
          <p role="alert" className="text-sm text-error">
            {toApiError(create.error).message}
          </p>
        ) : null}

        {sent ? (
          <div role="status" className="space-y-2 rounded-md border border-border p-3 text-sm">
            <p className="font-medium">
              {tr("Invoice created")} <bdi>{sent.invoice.number}</bdi> · <bdi>{formatMoney(Number(sent.link.amount), sent.link.currency)}</bdi>
            </p>
            <p className="break-all text-xs text-muted-foreground" dir="ltr">
              {payUrl}
            </p>
            <Button size="sm" variant="outline" type="button" onClick={() => void copy()}>
              <Copy className="size-4" aria-hidden />
              {copied ? tr("Copied") : tr("Copy link")}
            </Button>
          </div>
        ) : null}
      </Panel>
    </Section>
  );
}
