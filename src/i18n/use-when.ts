import { useI18n } from "./provider";

/** A time stamp becomes a readable date; a phrase such as "2 hours ago" is translated. */
export function useWhen() {
  const { tr, formatDate } = useI18n();
  return (value: string) => (/^\d{4}-\d{2}-\d{2}/.test(value) ? formatDate(value) : tr(value));
}
