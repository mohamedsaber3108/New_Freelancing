import { createFileRoute, Link } from "@tanstack/react-router";

import { CTABanner, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { Badge } from "@/components/ui/badge";
import { blogPosts } from "@/features/marketing/content";
import { PublicShell } from "@/layouts/public-shell";
import { Reveal } from "@/components/motion/reveal";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/blog/")({
  head: () =>
    meta(
      "Blog — writing on problem-first work",
      "Essays and playbooks on scoping uncertain work, verifying outcomes and running delivery that holds up.",
    ),
  component: BlogIndexPage,
});

function BlogIndexPage() {
  const tr = useTr();
  return (
    <PublicShell>
      <PageHero
        eyebrow={tr("Blog")}
        title={tr("Writing on problem-first work.")}
        body={tr("Short, practical pieces from the people building the platform.")}
      />
      <Section>
        <SectionIntro title={tr("Latest")} />
        <Reveal as="ul" className="mt-10 grid gap-4 lg:grid-cols-3">
          {blogPosts.map((post) => (
            <li key={post.slug}>
              <Link
                to="/blog/$slug"
                params={{ slug: post.slug }}
                className="focus-ring flex h-full flex-col rounded-lg border border-border bg-card p-6 transition-colors hover:border-primary/40"
              >
                <Badge variant="secondary" className="w-fit">
                  {tr(post.category)}
                </Badge>
                <h2 className="mt-4 text-lg font-semibold tracking-[-0.02em]">{tr(post.title)}</h2>
                <p className="mt-3 flex-1 text-sm leading-relaxed text-muted-foreground">
                  {tr(post.excerpt)}
                </p>
                <p className="mt-5 text-xs text-muted-foreground">
                  {post.date} · {tr(post.readingTime)}
                </p>
              </Link>
            </li>
          ))}
        </Reveal>
      </Section>
      <CTABanner />
    </PublicShell>
  );
}
