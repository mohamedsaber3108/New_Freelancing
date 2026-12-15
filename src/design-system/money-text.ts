import { usePreferencesStore } from "@/stores/preferences-store";

import { formatMoney } from "./money-format";

/**
 * The one plain-string money formatter, for text that cannot hold a component (labels, template
 * strings, table cells that need a string). Whole units in the active locale. Where JSX is allowed
 * use MoneyAmount, which also isolates the digits for right-to-left text.
 */
export const money = (amount: number, currency = "USD", maximumFractionDigits: number | undefined = 0) =>
  formatMoney(amount, currency, usePreferencesStore.getState().locale, maximumFractionDigits);
