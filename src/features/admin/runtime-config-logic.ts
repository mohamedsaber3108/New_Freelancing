/**
 * Checks the runtime config forms run before sending (Spec 12 task 6). No imports, so
 * `scripts/gaps-12.test.mjs` runs them under node. The same limits are enforced on the server
 * (apps/core/runtime_config.py, apps/staffapi/admin_ops.py); the server answer wins.
 */
export const AI_BUDGET_KEYS = ["user_daily", "org_monthly", "engine_daily", "global_monthly"] as const;

function num(text: string): number {
  return text.trim() === "" ? Number.NaN : Number(text);
}

export function checkBudget(text: string, max = 100000): string | null {
  const n = num(text);
  if (!Number.isFinite(n) || n < 0 || n > max) return `0 – ${max}`;
  return Math.round(n * 100) / 100 === n ? null : "2";
}

export function checkShare(text: string, max = 0.5): string | null {
  const n = num(text);
  if (!Number.isFinite(n) || n < 0 || n > max) return `0 – ${max}`;
  return Math.round(n * 100) / 100 === n ? null : "2";
}

/** Weights must each be 0 to 1 and add up to 1 (within 0.001), like RankingConfig.clean. */
export function checkWeights(weights: Record<string, string>): Record<string, string> {
  const errors: Record<string, string> = {};
  let sum = 0;
  for (const [k, v] of Object.entries(weights)) {
    const n = num(v);
    if (!Number.isFinite(n) || n < 0 || n > 1) errors[k] = "0 – 1";
    else sum += n;
  }
  if (Object.keys(errors).length === 0 && Math.abs(sum - 1) > 0.001) errors["_sum"] = "1";
  return errors;
}

export function checkPayout(day: string, hour: string): Record<string, string> {
  const errors: Record<string, string> = {};
  const d = num(day);
  const h = num(hour);
  if (!Number.isInteger(d) || d < 0 || d > 6) errors["dayOfWeek"] = "0 – 6";
  if (!Number.isInteger(h) || h < 0 || h > 23) errors["hour"] = "0 – 23";
  return errors;
}

export function toWeights(weights: Record<string, string>): Record<string, number> {
  return Object.fromEntries(Object.entries(weights).map(([k, v]) => [k, Number(v)]));
}

export function changedOnly(
  draft: Record<string, string>,
  base: Record<string, string>,
): Record<string, string> {
  return Object.fromEntries(Object.entries(draft).filter(([k, v]) => v !== base[k]));
}
