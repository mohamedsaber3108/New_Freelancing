import { useI18n } from "@/i18n/provider";
import { LazyTooltip } from "@/components/ui/lazy-tooltip";
import { cn } from "@/lib/utils";
import { formatBreakdown, formatMoney, type MoneyBreakdownLine } from "./money-format";

/**
 * The one way to show a money amount.
 * Uses Intl.NumberFormat with the active locale (ar-EG / en-US) and the ISO currency, tabular digits,
 * and a bidi-isolated span so Arabic digits and currency signs keep their order inside RTL text.
 */
export function MoneyAmount({
  amount,
  currency,
  maximumFractionDigits,
  breakdown,
  className,
}: {
  amount: number;
  /** ISO 4217 code. Never a symbol. */
  currency: string;
  /** Defaults to the currency's own precision (2 for USD/EUR/EGP). */
  maximumFractionDigits?: number;
  /** When given, hover or focus shows how the amount is made up (for example subtotal, fee, tax). */
  breakdown?: MoneyBreakdownLine[];
  className?: string;
}) {
  const { locale } = useI18n();
  const text = formatMoney(amount, currency, locale, maximumFractionDigits);
  if (!breakdown || breakdown.length === 0) {
    return <bdi className={cn("tabular-nums", className)}>{text}</bdi>;
  }
  const lines = formatBreakdown(breakdown, currency, locale, maximumFractionDigits);
  return (
    <LazyTooltip
      content={
        <dl className="space-y-1">
          {lines.map((l) => (
            <div key={l.label} className="flex justify-between gap-4">
              <dt>{l.label}</dt>
              <dd className="tabular-nums">
                <bdi>{l.text}</bdi>
              </dd>
            </div>
          ))}
        </dl>
      }
    >
      <bdi
        tabIndex={0}
        className={cn(
          "tabular-nums cursor-help underline decoration-dotted underline-offset-4",
          className,
        )}
      >
        {text}
      </bdi>
    </LazyTooltip>
  );
}

const SYMBOL_CURRENCY: Record<string, string> = { $: "USD", "€": "EUR", "£": "GBP" };

/**
 * Reads the whole-number strings the finance API sends today (for example "$1,250").
 * Returns null for anything else so the caller shows the server text unchanged.
 * shortcut: remove when the API returns numeric amount + ISO currency (see PR "Needs another spec").
 */
export function parseServerMoney(
  value: string,
  fallbackCurrency?: string,
): { amount: number; currency: string } | null {
  const m = /^([$€£])?([0-9]{1,3}(?:,[0-9]{3})*|[0-9]+)$/.exec(value.trim());
  if (!m) return null;
  const currency = m[1] ? SYMBOL_CURRENCY[m[1]] : fallbackCurrency;
  if (!currency) return null;
  return { amount: Number(m[2]!.replace(/,/g, "")), currency };
}

/** MoneyAmount for a server string; falls back to the raw text when it cannot be read safely. */
export function ServerMoney({
  value,
  currency,
  className,
}: {
  value: string;
  currency?: string;
  className?: string;
}) {
  const parsed = parseServerMoney(value, currency);
  if (!parsed) return <bdi className={cn("tabular-nums", className)}>{value}</bdi>;
  return (
    <MoneyAmount
      amount={parsed.amount}
      currency={parsed.currency}
      maximumFractionDigits={0}
      {...(className ? { className } : {})}
    />
  );
}
