import { createFileRoute, Link } from "@tanstack/react-router";
import { motion } from "motion/react";

import { CTABanner, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { Badge } from "@/components/ui/badge";
import { blogPosts } from "@/features/marketing/content";
import { fadeUp, stagger } from "@/animations/presets";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/blog/")({
  head: () =>
    meta(
      "Blog — writing on problem-first work",
      "Essays and playbooks on scoping uncertain work, verifying outcomes and running delivery that holds up.",
    ),
  component: BlogIndexPage,
});

function BlogIndexPage() {
  return (
    <PublicShell>
      <PageHero eyebrow="Blog" title="Writing on problem-first work." body="Short, practical pieces from the people building the platform." />
      <Section>
        <SectionIntro title="Latest" />
        <motion.ul
          initial="hidden"
          whileInView="visible"
          viewport={{ once: true, amount: 0.15 }}
          variants={stagger(0.06)}
          className="mt-10 grid gap-4 lg:grid-cols-3"
        >
          {blogPosts.map((post) => (
            <motion.li key={post.slug} variants={fadeUp}>
              <Link
                to="/blog/$slug"
                params={{ slug: post.slug }}
                className="focus-ring flex h-full flex-col rounded-2xl border border-border/70 bg-card p-6 transition-colors hover:border-primary/40"
              >
                <Badge variant="secondary" className="w-fit">{post.category}</Badge>
                <h2 className="mt-4 text-lg font-semibold tracking-[-0.02em]">{post.title}</h2>
                <p className="mt-3 flex-1 text-sm leading-relaxed text-muted-foreground">{post.excerpt}</p>
                <p className="mt-5 text-xs text-muted-foreground">
                  {post.date} · {post.readingTime}
                </p>
              </Link>
            </motion.li>
          ))}
        </motion.ul>
      </Section>
      <CTABanner />
    </PublicShell>
  );
}
