/**
 * Point-of-action legal notices (specs 10 §44 and 10B §12, §46).
 *
 * Small, honest notices shown AT the point of a sensitive action — not buried in the footer.
 * They link to the relevant current policy pages. They deliberately make no claims about fees,
 * providers, or security beyond what the linked policies state.
 */
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";

/** Shown at checkout / payment confirmation. */
export function PaymentTermsNotice({ className }: { className?: string }) {
  const { tr } = useI18n();
  return (
    <p className={cn("text-xs leading-relaxed text-muted-foreground", className)}>
      {tr("By confirming payment, you agree to the applicable")}{" "}
      <a href="/legal/payments-refunds" className="text-primary underline-offset-4 hover:underline">
        {tr("Payment, refund & cancellation terms")}
      </a>
      {tr(". Fees, taxes and any currency conversion are shown before you confirm.")}{" "}
      <a href="/legal/payment-security" className="text-primary underline-offset-4 hover:underline">
        {tr("How payments are secured")}
      </a>
      .
    </p>
  );
}

/** Shown at payout / bank destination setup. */
export function PayoutNotice({ className }: { className?: string }) {
  const { tr } = useI18n();
  return (
    <p className={cn("text-xs leading-relaxed text-muted-foreground", className)}>
      {tr(
        "Payment and payout information may be processed by approved payment, banking or identity-verification providers. USAM stores provider references rather than raw payment credentials where supported.",
      )}{" "}
      <a href="/legal/payment-security" className="text-primary underline-offset-4 hover:underline">
        {tr("Payment & card security")}
      </a>
      .
    </p>
  );
}

/** Compact AI notice shown in AI surfaces (e.g. Dalel). */
export function AiUseNotice({ className }: { className?: string }) {
  const { tr } = useI18n();
  return (
    <p className={cn("text-xs leading-relaxed text-muted-foreground", className)}>
      {tr(
        "Dalel uses AI to understand your request and recommend options. AI outputs may be imperfect; marketplace facts are checked against USAM systems.",
      )}{" "}
      <a href="/legal/ai-data-use" className="text-primary underline-offset-4 hover:underline">
        {tr("How USAM uses AI")}
      </a>
      .
    </p>
  );
}
