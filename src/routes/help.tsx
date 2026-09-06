import { createFileRoute, Link } from "@tanstack/react-router";
import { Search } from "lucide-react";
import { useState } from "react";

import { CTABanner, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { EmptyState } from "@/components/states/state-views";
import { Input } from "@/components/ui/input";
import { helpTopics } from "@/features/marketing/content";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/help")({
  head: () =>
    meta(
      "Help centre — answers about scope, payments and delivery",
      "Guides on AI discovery, milestone funding, QA, acceptance, verification and account security.",
    ),
  component: HelpPage,
});

function HelpPage() {
  const [query, setQuery] = useState("");
  const topics = helpTopics
    .map((topic) => ({
      ...topic,
      items: topic.items.filter((item) => item.toLowerCase().includes(query.toLowerCase())),
    }))
    .filter((topic) => topic.items.length > 0);

  return (
    <PublicShell>
      <PageHero eyebrow="Help centre" title="Answers, without the run-around." body="Search the guides, or contact us and a person will pick it up.">
        <div className="relative mt-8 max-w-xl">
          <Search className="pointer-events-none absolute start-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" aria-hidden />
          <Input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search help articles"
            aria-label="Search help articles"
            className="h-12 ps-10"
          />
        </div>
      </PageHero>
      <Section>
        <SectionIntro title="Browse by topic" />
        {topics.length === 0 ? (
          <div className="mt-10">
            <EmptyState
              title="No articles match that search"
              description="Try a different term, or contact support directly."
            />
          </div>
        ) : (
          <div className="mt-10 grid gap-4 sm:grid-cols-2">
            {topics.map((topic) => (
              <div key={topic.title} className="rounded-2xl border border-border/70 bg-card p-6">
                <h2 className="text-sm font-semibold">{topic.title}</h2>
                <ul className="mt-4 space-y-2">
                  {topic.items.map((item) => (
                    <li key={item}>
                      <Link to="/contact" className="focus-ring rounded text-sm text-muted-foreground hover:text-foreground">
                        {item}
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        )}
      </Section>
      <CTABanner
        title="Still stuck?"
        body="Support answers within one business day, faster on active engagements."
        primary={{ label: "Contact support", to: "/contact" }}
        secondary={{ label: "Platform status", to: "/status" }}
      />
    </PublicShell>
  );
}
