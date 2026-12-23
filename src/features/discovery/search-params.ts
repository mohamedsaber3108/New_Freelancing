/**
 * Search page URL values. A string is kept, anything else falls back to the default. Written by
 * hand (not zod) so the schema library stays out of the main bundle; scripts/zod4.test.mjs checks
 * it against the zod schema it replaced.
 */
const text = (value: unknown, fallback: string) => (typeof value === "string" ? value : fallback);

export const validateSearchParams = (
  search: Record<string, unknown>,
): { q?: string; mode?: string } => ({
  q: text(search["q"], ""),
  mode: text(search["mode"], "talent"),
});
