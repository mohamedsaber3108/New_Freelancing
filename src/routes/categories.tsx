import { createFileRoute, Link } from "@tanstack/react-router";
import { motion } from "motion/react";

import { CTABanner, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { categories } from "@/features/marketing/content";
import { fadeUp, stagger } from "@/animations/presets";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/categories")({
  head: () =>
    meta(
      "Categories — every discipline on the platform",
      "Browse talent, services, solutions and teams by discipline, from engineering and data to growth, commerce and advisory.",
    ),
  component: CategoriesPage,
});

function CategoriesPage() {
  return (
    <PublicShell>
      <PageHero
        eyebrow="Categories"
        title="Every discipline, one delivery standard."
        body="Category is only a starting point. Whatever you browse, the scope, funding, QA and verification work the same way."
        primary={{ label: "Start with a problem instead", to: "/explore" }}
      />
      <Section>
        <SectionIntro title="Browse by discipline" />
        <motion.ul
          initial="hidden"
          whileInView="visible"
          viewport={{ once: true, amount: 0.15 }}
          variants={stagger(0.05)}
          className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-4"
        >
          {categories.map((category) => (
            <motion.li key={category.name} variants={fadeUp}>
              <Link
                to="/talent"
                className="focus-ring block h-full rounded-2xl border border-border/70 bg-card p-6 transition-colors hover:border-primary/40"
              >
                <category.icon className="size-5 text-primary" aria-hidden />
                <h2 className="mt-4 text-sm font-semibold">{category.name}</h2>
                <p className="mt-1 text-sm text-muted-foreground">{category.count} providers</p>
              </Link>
            </motion.li>
          ))}
        </motion.ul>
      </Section>
      <CTABanner />
    </PublicShell>
  );
}
