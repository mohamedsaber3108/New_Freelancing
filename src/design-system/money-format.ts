/**
 * Pure money formatting shared by MoneyAmount and the plain-string `money()` helpers.
 * No React and no store import, so a node test can run it.
 */
export type MoneyLocale = "en" | "ar";

export function formatMoney(
  amount: number,
  currency: string,
  locale: MoneyLocale,
  maximumFractionDigits?: number,
): string {
  const tag = locale === "ar" ? "ar-EG" : "en-US";
  try {
    return new Intl.NumberFormat(tag, {
      style: "currency",
      currency,
      ...(maximumFractionDigits === undefined ? {} : { maximumFractionDigits }),
    }).format(amount);
  } catch {
    // Unknown currency code: show the plain number and the code rather than a wrong symbol.
    return `${new Intl.NumberFormat(tag).format(amount)} ${currency}`;
  }
}

export type MoneyBreakdownLine = { label: string; amount: number };

/** Lines for the breakdown tooltip, each formatted in the same currency and locale. */
export function formatBreakdown(
  lines: MoneyBreakdownLine[],
  currency: string,
  locale: MoneyLocale,
  maximumFractionDigits?: number,
): { label: string; text: string }[] {
  return lines.map((l) => ({ label: l.label, text: formatMoney(l.amount, currency, locale, maximumFractionDigits) }));
}
