import { Link } from "@tanstack/react-router";
import type { ComponentType, ReactNode } from "react";

import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Reveal } from "@/components/motion/reveal";
import type { PublicPath } from "@/navigation/nav-config";
import { cn } from "@/lib/utils";
import { serializeJsonLd, type JsonLd } from "@/components/seo/json-ld";
import { headText } from "@/i18n/locale";
import { useTr } from "@/i18n/provider";

export function Container({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={cn("mx-auto w-full max-w-7xl px-4 sm:px-6", className)}>{children}</div>;
}

export function Section({
  children,
  className,
  muted,
  id,
}: {
  children: ReactNode;
  className?: string;
  muted?: boolean;
  id?: string;
}) {
  return (
    <section id={id} className={cn("py-16 sm:py-20", muted && "bg-surface-2", className)}>
      <Container>{children}</Container>
    </section>
  );
}

export function SectionIntro({
  eyebrow,
  title,
  body,
  align = "start",
}: {
  eyebrow?: string;
  title: string;
  body?: string;
  align?: "start" | "center";
}) {
  const tr = useTr();
  return (
    <Reveal className={cn("max-w-2xl", align === "center" && "mx-auto text-center")}>
      {eyebrow ? (
        <p className="mb-3 text-xs font-medium uppercase tracking-[0.18em] text-primary">
          {tr(eyebrow)}
        </p>
      ) : null}
      <h2 className="text-balance text-3xl font-semibold tracking-[-0.03em] sm:text-4xl">
        {tr(title)}
      </h2>
      {body ? <p className="mt-4 text-base leading-relaxed text-muted-foreground">{tr(body)}</p> : null}
    </Reveal>
  );
}

export function PageHero({
  eyebrow,
  title,
  body,
  primary,
  secondary,
  children,
}: {
  eyebrow?: string;
  title: string;
  body?: string;
  primary?: { label: string; to: PublicPath };
  secondary?: { label: string; to: PublicPath };
  children?: ReactNode;
}) {
  const tr = useTr();
  return (
    <section className="relative overflow-hidden border-b border-border">
      <div className="pointer-events-none absolute inset-0 bg-blueprint" aria-hidden />

      <Container className="relative py-16 sm:py-24">
        {/* No entrance animation: the hero is in the server HTML and visible at once. A hidden
            first state would hold back the largest paint until the bundle has loaded. */}
        <div className="max-w-3xl">
          {eyebrow ? (
            <div>
              <Badge variant="secondary" className="mb-4 rounded-full px-3 py-1 text-xs">
                {tr(eyebrow)}
              </Badge>
            </div>
          ) : null}
          <h1 className="text-balance text-4xl font-semibold tracking-[-0.035em] sm:text-5xl lg:text-6xl">
            {tr(title)}
          </h1>
          {body ? (
            <p className="mt-5 max-w-2xl text-lg leading-relaxed text-muted-foreground">{tr(body)}</p>
          ) : null}
          {primary || secondary ? (
            <div className="mt-8 flex flex-wrap gap-3">
              {primary ? (
                <Button asChild size="lg">
                  <Link to={primary.to}>{tr(primary.label)}</Link>
                </Button>
              ) : null}
              {secondary ? (
                <Button asChild size="lg" variant="outline">
                  <Link to={secondary.to}>{tr(secondary.label)}</Link>
                </Button>
              ) : null}
            </div>
          ) : null}
        </div>
        {children}
      </Container>
    </section>
  );
}

export interface FeatureItem {
  title: string;
  body: string;
  icon?: ComponentType<{ className?: string }>;
}

export function FeatureGrid({ items, columns = 3 }: { items: FeatureItem[]; columns?: 2 | 3 | 4 }) {
  const tr = useTr();
  const cols =
    columns === 2
      ? "sm:grid-cols-2"
      : columns === 4
        ? "sm:grid-cols-2 lg:grid-cols-4"
        : "sm:grid-cols-2 lg:grid-cols-3";
  return (
    <Reveal as="ul" className={cn("mt-10 grid gap-4", cols)}>
      {items.map((item) => (
        <li
          key={item.title}
          className="rounded-lg border border-border bg-card p-6 transition-colors hover:border-primary/40"
        >
          {item.icon ? (
            <span className="mb-4 grid size-10 place-items-center rounded-xl border border-border bg-surface text-primary">
              <item.icon className="size-5" />
            </span>
          ) : null}
          <h3 className="text-base font-semibold">{tr(item.title)}</h3>
          <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{tr(item.body)}</p>
        </li>
      ))}
    </Reveal>
  );
}

export function NumberedTimeline({ steps }: { steps: { label: string; body: string }[] }) {
  const tr = useTr();
  return (
    <Reveal
      as="ol"
      className="mt-10 grid gap-px overflow-hidden rounded-lg border border-border bg-border/70 sm:grid-cols-2 lg:grid-cols-4"
    >
      {steps.map((step, index) => (
        <li key={step.label} className="bg-card p-6">
          <span className="text-xs font-medium tabular-nums text-primary">
            {String(index + 1).padStart(2, "0")}
          </span>
          <h3 className="mt-3 text-sm font-semibold">{tr(step.label)}</h3>
          <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{tr(step.body)}</p>
        </li>
      ))}
    </Reveal>
  );
}

export function CTABanner({
  title = "What are you trying to get done?",
  body = "Describe the problem in your own words. AI discovery turns it into scope, price and the right way to deliver it.",
  primary = { label: "Start AI discovery", to: "/explore" as PublicPath },
  secondary = { label: "Talk to us", to: "/contact" as PublicPath },
}: {
  title?: string;
  body?: string;
  primary?: { label: string; to: PublicPath };
  secondary?: { label: string; to: PublicPath };
}) {
  const tr = useTr();
  return (
    <Section>
      <div className="relative overflow-hidden rounded-lg bg-primary px-6 py-14 text-center text-primary-foreground sm:px-12">
        <div className="pointer-events-none absolute inset-0 bg-blueprint opacity-40" aria-hidden />

        <div className="relative mx-auto max-w-2xl">
          <h2 className="text-balance text-3xl font-semibold tracking-[-0.03em] sm:text-4xl">
            {tr(title)}
          </h2>
          <p className="mt-4 text-primary-foreground/75">{tr(body)}</p>
          <div className="mt-8 flex flex-wrap justify-center gap-3">
            <Button asChild size="lg" variant="secondary">
              <Link to={primary.to}>{tr(primary.label)}</Link>
            </Button>
            <Button
              asChild
              size="lg"
              variant="outline"
              className="border-primary-foreground/30 bg-transparent text-primary-foreground hover:bg-primary-foreground/10 hover:text-primary-foreground"
            >
              <Link to={secondary.to}>{tr(secondary.label)}</Link>
            </Button>
          </div>
        </div>
      </div>
    </Section>
  );
}

/** Canonical site origin used for absolute SEO URLs (production domain). */
export const SITE_URL = "https://freelancing-platform.usamif.com";

type MetaOptions = {
  /** Path for canonical + og:url, e.g. "/services". */
  path?: string;
  /** Absolute https image URL for social previews. Defaults to the branded static image. */
  image?: string;
  type?: "website" | "article" | "profile";
  noindex?: boolean;
  /** Structured data (one document or several), each rendered as its own JSON-LD script. */
  jsonLd?: JsonLd | JsonLd[];
};

/**
 * Static branded preview image (public/og-default.png), for pages without their own card. Catalog
 * list and detail pages use the generated card instead (src/routes/og.$kind.$ident.tsx).
 */
export const DEFAULT_OG_IMAGE = `${SITE_URL}/og-default.png`;

/** Shared head() builder: title, description, OpenGraph, Twitter, canonical, JSON-LD. */
export function meta(englishTitle: string, englishDescription: string, options: MetaOptions = {}) {
  const title = headText(englishTitle);
  const description = headText(englishDescription);
  const { path, image = DEFAULT_OG_IMAGE, type = "website", noindex, jsonLd } = options;
  const url = path ? `${SITE_URL}${path}` : undefined;

  const metaTags: Record<string, string>[] = [
    { title },
    { name: "description", content: description },
    { property: "og:title", content: title },
    { property: "og:description", content: description },
    { property: "og:type", content: type },
    { property: "og:site_name", content: "USAM" },
    { name: "twitter:card", content: "summary_large_image" },
    { name: "twitter:title", content: title },
    { name: "twitter:description", content: description },
  ];
  if (url) metaTags.push({ property: "og:url", content: url });
  metaTags.push({ property: "og:image", content: image });
  metaTags.push({ name: "twitter:image", content: image });
  if (noindex) metaTags.push({ name: "robots", content: "noindex, nofollow" });

  // The language is chosen with ?lang=ar|en (the app reads it on load), so the alternates are
  // those URLs; x-default is the plain URL.
  const links = url
    ? [
        { rel: "canonical", href: url },
        { rel: "alternate", hreflang: "en", href: `${url}?lang=en` },
        { rel: "alternate", hreflang: "ar", href: `${url}?lang=ar` },
        { rel: "alternate", hreflang: "x-default", href: url },
      ]
    : [];
  const docs = jsonLd === undefined ? [] : Array.isArray(jsonLd) ? jsonLd : [jsonLd];

  return {
    meta: metaTags,
    ...(links.length ? { links } : {}),
    ...(docs.length
      ? {
          scripts: docs.map((doc) => ({
            type: "application/ld+json",
            children: serializeJsonLd(doc),
          })),
        }
      : {}),
  };
}
