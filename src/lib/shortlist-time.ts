/** Time left until a shortlist deadline. Pure, so a node test can check it. */

/** Time left until the deadline, formatted for the active locale ("in 5 hr."). */
export function formatTimeLeft(deadline: string | null, now: number, locale: string): string | null {
  if (!deadline) return null;
  const ms = new Date(deadline).getTime() - now;
  if (Number.isNaN(ms)) return null;
  const rtf = new Intl.RelativeTimeFormat(locale, { numeric: "always", style: "short" });
  const minutes = Math.max(0, Math.ceil(ms / 60_000));
  if (minutes >= 60) return rtf.format(Math.floor(minutes / 60), "hour");
  return rtf.format(minutes, "minute");
}
