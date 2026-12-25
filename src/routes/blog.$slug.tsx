import { createFileRoute, Link, notFound } from "@tanstack/react-router";

import { CTABanner, PageHero, Section, meta } from "@/components/marketing/page-kit";
import { NotFoundState } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { PublicShell } from "@/layouts/public-shell";
import { useTr } from "@/i18n/provider";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/blog/$slug")({
  // Loaded with the route, so the marketing content module is not part of every page's main chunk.
  loader: async ({ params }) => {
    const { blogPosts } = await import("@/features/marketing/content");
    const post = blogPosts.find((item) => item.slug === params.slug);
    if (!post) throw notFound();
    return { post };
  },
  head: ({ loaderData }) => {
    if (!loaderData) {
      return { meta: [{ title: headText("Article unavailable") }, { name: "robots", content: "noindex" }] };
    }
    return meta(`${loaderData.post.title} — USAM blog`, loaderData.post.excerpt);
  },
  notFoundComponent: ArticleNotFound,
  component: BlogPostPage,
});

function ArticleNotFound() {
  return (
    <PublicShell>
      <Section>
        <NotFoundState />
      </Section>
    </PublicShell>
  );
}

function BlogPostPage() {
  const tr = useTr();
  const { post } = Route.useLoaderData();
  return (
    <PublicShell>
      <PageHero eyebrow={tr(post.category)} title={tr(post.title)} body={tr(post.excerpt)} />
      <Section>
        <article className="mx-auto max-w-2xl">
          <div className="flex items-center gap-3 text-sm text-muted-foreground">
            <Badge variant="secondary">{tr(post.category)}</Badge>
            <span>
              {post.date} · {tr(post.readingTime)}
            </span>
          </div>
          <div className="mt-8 space-y-6 text-base leading-relaxed text-muted-foreground">
            {post.body.map((paragraph) => (
              <p key={paragraph.slice(0, 24)}>{tr(paragraph)}</p>
            ))}
          </div>
          <Link to="/blog" className="focus-ring mt-10 inline-block rounded text-sm text-primary">
            {tr("← Back to all writing")}
          </Link>
        </article>
      </Section>
      <CTABanner />
    </PublicShell>
  );
}
