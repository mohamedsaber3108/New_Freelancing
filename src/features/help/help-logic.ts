/**
 * Pure rules of the public help centre and the homepage numbers (Spec 12 task 8). No imports, so
 * `scripts/gaps-12.test.mjs` runs them under node. The server decides what is published and which
 * numbers clear the minimum sample; this file only chooses language, search and grouping, and it
 * checks the server's numbers a second time before they reach a visitor.
 */
export type HelpArticleRow = {
  slug: string;
  category: string;
  titleEn: string;
  titleAr: string;
  excerptEn: string;
  excerptAr: string;
  publishedAt: string | null;
};

export type Lang = "en" | "ar";

/** Arabic text when the article has it, else the English text, and say which one was used. */
export function articleText(a: HelpArticleRow, lang: Lang) {
  const ar = lang === "ar" && a.titleAr.trim() !== "";
  return {
    title: ar ? a.titleAr : a.titleEn,
    excerpt: ar && a.excerptAr.trim() !== "" ? a.excerptAr : a.excerptEn,
    fallback: lang === "ar" && !ar,
  };
}

export function filterArticles(rows: HelpArticleRow[], query: string, lang: Lang): HelpArticleRow[] {
  const q = query.trim().toLowerCase();
  if (!q) return rows;
  return rows.filter((a) => {
    const t = articleText(a, lang);
    return `${t.title} ${t.excerpt} ${a.titleEn}`.toLowerCase().includes(q);
  });
}

export function groupByCategory(rows: HelpArticleRow[]): { category: string; items: HelpArticleRow[] }[] {
  const map = new Map<string, HelpArticleRow[]>();
  for (const a of rows) map.set(a.category, [...(map.get(a.category) ?? []), a]);
  return [...map.entries()]
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([category, items]) => ({ category, items }));
}

/** "payments-and-refunds" -> "Payments and refunds". Staff type the category; show it readably. */
export function humanCategory(category: string): string {
  const text = category.replace(/[-_]+/g, " ").trim();
  return text ? text.charAt(0).toUpperCase() + text.slice(1) : category;
}

export const METRIC_KEYS = ["published_services", "verified_providers", "milestones_released"] as const;
export type MetricKey = (typeof METRIC_KEYS)[number];

export type HomepageMetrics = {
  minSample: number;
  metrics: { key: string; value: number; asOf: string }[];
};

/** Known keys with a whole, non-negative number at or above the server's minimum sample. */
export function visibleMetrics(data: HomepageMetrics | undefined) {
  if (!data || !Array.isArray(data.metrics)) return [];
  const floor = Number.isFinite(data.minSample) ? data.minSample : Number.POSITIVE_INFINITY;
  return data.metrics.filter(
    (m): m is { key: MetricKey; value: number; asOf: string } =>
      (METRIC_KEYS as readonly string[]).includes(m.key) &&
      Number.isInteger(m.value) &&
      m.value >= 0 &&
      m.value >= floor,
  );
}
