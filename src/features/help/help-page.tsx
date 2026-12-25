/**
 * Public help centre (Spec 12 task 8). Lists the articles staff published in the admin Content
 * screen (GET /help/articles), grouped by category, with search. Nothing is invented: with no
 * published article the page says so and points to support. Drafts never reach this API.
 */
import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { Search } from "lucide-react";
import { useState } from "react";

import { CTABanner, PageHero, Section, SectionIntro } from "@/components/marketing/page-kit";
import { AsyncState, CardSkeleton, EmptyState } from "@/components/states/state-views";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { helpFor } from "@/i18n/help";
import { useI18n } from "@/i18n/provider";
import { PublicShell } from "@/layouts/public-shell";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import { helpService } from "@/services/help";

import { articleText, filterArticles, groupByCategory, humanCategory, type Lang } from "./help-logic";

export function HelpPage() {
  const { tr, locale } = useI18n();
  const h = helpFor(locale);
  const lang: Lang = locale === "ar" ? "ar" : "en";
  const [query, setQuery] = useState("");
  const list = useQuery({
    queryKey: ["help", "articles"],
    queryFn: helpService.articles,
    enabled: !IS_MOCK_TRANSPORT,
  });

  return (
    <PublicShell>
      <PageHero eyebrow={tr(h.eyebrow)} title={tr(h.title)} body={tr(h.body)}>
        <div className="relative mt-8 max-w-xl">
          <Search
            className="pointer-events-none absolute start-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground"
            aria-hidden
          />
          <Input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder={h.searchLabel}
            aria-label={h.searchLabel}
            className="h-12 ps-10"
          />
        </div>
      </PageHero>
      <Section>
        <SectionIntro title={h.browse} />
        <div className="mt-10">
          {IS_MOCK_TRANSPORT ? (
            <EmptyState title={h.emptyTitle} body={h.emptyBody} />
          ) : (
            <AsyncState
              query={list}
              skeleton={<CardSkeleton rows={2} />}
              isEmpty={(data) => data.articles.length === 0}
              empty={<EmptyState title={h.emptyTitle} body={h.emptyBody} />}
            >
              {(data) => {
                const groups = groupByCategory(filterArticles(data.articles, query, lang));
                if (groups.length === 0) {
                  return <EmptyState title={h.noMatch} body={h.noMatchBody} />;
                }
                return (
                  <div className="grid gap-4 sm:grid-cols-2" data-testid="help-articles">
                    {groups.map((g) => (
                      <Card key={g.category} className="rounded-lg border-border p-6 shadow-none">
                        <h2 className="text-sm font-semibold">{humanCategory(g.category)}</h2>
                        <ul className="mt-4 space-y-3">
                          {g.items.map((a) => {
                            const text = articleText(a, lang);
                            return (
                              <li key={a.slug}>
                                <Link
                                  to="/help/$slug"
                                  params={{ slug: a.slug }}
                                  className="focus-ring rounded text-sm font-medium hover:underline"
                                >
                                  <bdi dir="auto">{text.title}</bdi>
                                </Link>
                                {text.excerpt ? (
                                  <p className="mt-0.5 text-xs text-muted-foreground">
                                    <bdi dir="auto">{text.excerpt}</bdi>
                                  </p>
                                ) : null}
                              </li>
                            );
                          })}
                        </ul>
                      </Card>
                    ))}
                  </div>
                );
              }}
            </AsyncState>
          )}
        </div>
      </Section>
      <CTABanner
        title={h.stillStuck}
        body={h.stillStuckBody}
        primary={{ label: h.contact, to: "/contact" }}
        secondary={{ label: h.status, to: "/status" }}
      />
    </PublicShell>
  );
}
