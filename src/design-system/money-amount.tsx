import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";

/**
 * The one way to show a money amount.
 * Uses Intl.NumberFormat with the active locale (ar-EG / en-US) and the ISO currency, tabular digits,
 * and a bidi-isolated span so Arabic digits and currency signs keep their order inside RTL text.
 */
export function MoneyAmount({
  amount,
  currency,
  maximumFractionDigits,
  className,
}: {
  amount: number;
  /** ISO 4217 code. Never a symbol. */
  currency: string;
  /** Defaults to the currency's own precision (2 for USD/EUR/EGP). */
  maximumFractionDigits?: number;
  className?: string;
}) {
  const { locale } = useI18n();
  let text: string;
  try {
    text = new Intl.NumberFormat(locale === "ar" ? "ar-EG" : "en-US", {
      style: "currency",
      currency,
      ...(maximumFractionDigits === undefined ? {} : { maximumFractionDigits }),
    }).format(amount);
  } catch {
    // Unknown currency code: show the plain number and the code rather than a wrong symbol.
    text = `${new Intl.NumberFormat(locale === "ar" ? "ar-EG" : "en-US").format(amount)} ${currency}`;
  }
  return <bdi className={cn("tabular-nums", className)}>{text}</bdi>;
}

const SYMBOL_CURRENCY: Record<string, string> = { $: "USD", "€": "EUR", "£": "GBP" };

/**
 * Reads the whole-number strings the finance API sends today (for example "$1,250").
 * Returns null for anything else so the caller shows the server text unchanged.
 * shortcut: remove when the API returns numeric amount + ISO currency (see PR "Needs another spec").
 */
export function parseServerMoney(value: string, fallbackCurrency?: string): { amount: number; currency: string } | null {
  const m = /^([$€£])?([0-9]{1,3}(?:,[0-9]{3})*|[0-9]+)$/.exec(value.trim());
  if (!m) return null;
  const currency = m[1] ? SYMBOL_CURRENCY[m[1]] : fallbackCurrency;
  if (!currency) return null;
  return { amount: Number(m[2]!.replace(/,/g, "")), currency };
}

/** MoneyAmount for a server string; falls back to the raw text when it cannot be read safely. */
export function ServerMoney({ value, currency, className }: { value: string; currency?: string; className?: string }) {
  const parsed = parseServerMoney(value, currency);
  if (!parsed) return <bdi className={cn("tabular-nums", className)}>{value}</bdi>;
  return <MoneyAmount amount={parsed.amount} currency={parsed.currency} maximumFractionDigits={0} {...(className ? { className } : {})} />;
}
