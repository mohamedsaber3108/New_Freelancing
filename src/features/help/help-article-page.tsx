/** One published help article (Spec 12 task 8). Plain text only: paragraphs split on blank lines. */
import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "@tanstack/react-router";

import { Section } from "@/components/marketing/page-kit";
import { AsyncState, CardSkeleton, EmptyState } from "@/components/states/state-views";
import { helpFor } from "@/i18n/help";
import { useI18n } from "@/i18n/provider";
import { PublicShell } from "@/layouts/public-shell";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import { helpService } from "@/services/help";

import { articleText, type Lang } from "./help-logic";

export function HelpArticlePage() {
  const { slug } = useParams({ from: "/help_/$slug" });
  const { locale, formatDate } = useI18n();
  const h = helpFor(locale);
  const lang: Lang = locale === "ar" ? "ar" : "en";
  const query = useQuery({
    queryKey: ["help", "article", slug],
    queryFn: () => helpService.article(slug),
    enabled: !IS_MOCK_TRANSPORT,
    retry: false,
  });
  return (
    <PublicShell>
      <Section>
        <Link to="/help" className="focus-ring rounded text-sm text-muted-foreground hover:text-foreground">
          {h.back}
        </Link>
        <div className="mt-6 max-w-2xl">
          {IS_MOCK_TRANSPORT ? (
            <EmptyState title={h.notFound} body={h.notFoundBody} />
          ) : (
            <AsyncState query={query} skeleton={<CardSkeleton rows={2} />}>
              {(a) => {
                const text = articleText(a, lang);
                const body = lang === "ar" && a.bodyAr.trim() ? a.bodyAr : a.bodyEn;
                return (
                  <article className="space-y-4">
                    <h1 className="text-balance text-2xl font-semibold tracking-[-0.02em]">
                      <bdi dir="auto">{text.title}</bdi>
                    </h1>
                    {text.fallback ? (
                      <p className="text-xs text-muted-foreground">{h.notTranslated}</p>
                    ) : null}
                    {a.publishedAt ? (
                      <p className="text-xs text-muted-foreground">
                        {h.updated} <bdi>{formatDate(a.publishedAt)}</bdi>
                      </p>
                    ) : null}
                    {body
                      .split(/\n{2,}/)
                      .filter((p) => p.trim())
                      .map((p, i) => (
                        <p key={i} className="whitespace-pre-line text-sm leading-relaxed">
                          <bdi dir="auto">{p}</bdi>
                        </p>
                      ))}
                  </article>
                );
              }}
            </AsyncState>
          )}
        </div>
      </Section>
    </PublicShell>
  );
}
