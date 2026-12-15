/** Public help centre and homepage numbers (Spec 12 task 8). Real API only. */
import type { HelpArticleRow, HomepageMetrics } from "@/features/help/help-logic";

import { apiRequest } from "./api-client";

export type HelpArticle = HelpArticleRow & { bodyEn: string; bodyAr: string };

export const helpService = {
  articles: () => apiRequest<{ articles: HelpArticleRow[] }>("/help/articles"),
  article: (slug: string) => apiRequest<HelpArticle>(`/help/articles/${encodeURIComponent(slug)}`),
  homepageMetrics: () => apiRequest<HomepageMetrics>("/public/homepage-metrics"),
};
