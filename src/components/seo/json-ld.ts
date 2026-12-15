/**
 * Structured data (JSON-LD) builders. Pure functions, no imports, so node tests can parse them.
 *
 * Rule: a builder only writes a property when the page really shows that content. There is no
 * Review or AggregateRating builder: `Service.rating` and `review_count` are counters, not verified
 * reviews, so no rating markup is produced until the backend exposes verified reviews.
 */

export type JsonLd = Record<string, unknown>;

const CONTEXT = "https://schema.org";

const abs = (siteUrl: string, path: string) => `${siteUrl.replace(/\/$/, "")}${path}`;

/** Drop empty strings, nulls, undefined and empty arrays so no empty property is published. */
function clean<T extends JsonLd>(value: T): T {
  const out: JsonLd = {};
  for (const [k, v] of Object.entries(value)) {
    if (v === undefined || v === null || v === "") continue;
    if (Array.isArray(v) && v.length === 0) continue;
    out[k] = v;
  }
  return out as T;
}

export function organizationJsonLd(opts: { siteUrl: string; name: string; logoPath?: string }): JsonLd {
  return clean({
    "@context": CONTEXT,
    "@type": "Organization",
    name: opts.name,
    url: abs(opts.siteUrl, "/"),
    logo: opts.logoPath ? abs(opts.siteUrl, opts.logoPath) : undefined,
  });
}

/** WebSite without SearchAction: the site search is not a crawlable URL template. */
export function websiteJsonLd(opts: { siteUrl: string; name: string; languages?: string[] }): JsonLd {
  return clean({
    "@context": CONTEXT,
    "@type": "WebSite",
    name: opts.name,
    url: abs(opts.siteUrl, "/"),
    inLanguage: opts.languages,
  });
}

export type Crumb = { name: string; path: string };

export function breadcrumbJsonLd(siteUrl: string, crumbs: Crumb[]): JsonLd | null {
  if (crumbs.length < 2) return null;
  return {
    "@context": CONTEXT,
    "@type": "BreadcrumbList",
    itemListElement: crumbs.map((c, i) => ({
      "@type": "ListItem",
      position: i + 1,
      name: c.name,
      item: abs(siteUrl, c.path),
    })),
  };
}

export type ServiceInput = {
  name: string;
  description?: string;
  path: string;
  providerName?: string;
  providerPath?: string;
  /** Lowest real package price as a decimal string, and its currency. Both or neither. */
  priceFrom?: string;
  currency?: string;
};

export function serviceJsonLd(siteUrl: string, s: ServiceInput): JsonLd {
  const hasPrice = Boolean(s.priceFrom && s.currency);
  return clean({
    "@context": CONTEXT,
    "@type": "Service",
    name: s.name,
    description: s.description,
    url: abs(siteUrl, s.path),
    provider: s.providerName
      ? clean({
          "@type": "Organization",
          name: s.providerName,
          url: s.providerPath ? abs(siteUrl, s.providerPath) : undefined,
        })
      : undefined,
    offers: hasPrice
      ? { "@type": "Offer", price: s.priceFrom, priceCurrency: s.currency, url: abs(siteUrl, s.path) }
      : undefined,
  });
}

export type PersonInput = {
  type: "Person" | "Organization";
  name: string;
  description?: string;
  jobTitle?: string;
  path: string;
  location?: string;
  skills?: string[];
};

/** ProfilePage wrapping the person. An agency or company is an Organization, not a Person. */
export function profilePageJsonLd(siteUrl: string, p: PersonInput): JsonLd {
  const url = abs(siteUrl, p.path);
  const entity =
    p.type === "Person"
      ? clean({
          "@type": "Person",
          name: p.name,
          description: p.description,
          jobTitle: p.jobTitle,
          url,
          homeLocation: p.location ? { "@type": "Place", name: p.location } : undefined,
          knowsAbout: p.skills,
        })
      : clean({
          "@type": "Organization",
          name: p.name,
          description: p.description,
          url,
          areaServed: p.location,
          knowsAbout: p.skills,
        });
  return { "@context": CONTEXT, "@type": "ProfilePage", url, mainEntity: entity };
}

/** What `GET /seo/meta/<kind>/<id>` returns (apps/growth/seo.py::page_meta). */
export type PageMeta = {
  kind: string;
  title: string;
  description: string;
  path: string;
  ogType: "website" | "profile" | "article";
  /** Absolute URL of the provider's uploaded avatar, or "" when there is none. */
  image?: string;
  noindex: boolean;
  breadcrumbs: Crumb[];
  entity:
    | null
    | ({ type: "Service" } & {
        name: string;
        description?: string;
        providerName?: string;
        providerPath?: string;
        priceFrom?: string;
        currency?: string;
      })
    | { type: "Person" | "Organization"; name: string; description?: string; jobTitle?: string; location?: string; skills?: string[] };
};

/**
 * The og:image for a catalog page: the entity's own image when the API sent a safe absolute URL,
 * otherwise undefined so the caller keeps the site default. No image service, nothing generated.
 */
export function ogImageFor(meta: Pick<PageMeta, "image">): string | undefined {
  const url = meta.image?.trim();
  return url && /^https?:\/\/[^\s"'<>]+$/.test(url) ? url : undefined;
}

export type FaqItem = { q: string; a: string };

/**
 * FAQPage markup. Pass only questions that are visible on the same page, with the same text.
 * Returns null when no item has both a question and an answer, so an empty page emits nothing.
 */
export function faqPageJsonLd(items: FaqItem[]): JsonLd | null {
  const real = items.filter((i) => i.q.trim() && i.a.trim());
  if (real.length === 0) return null;
  return {
    "@context": CONTEXT,
    "@type": "FAQPage",
    mainEntity: real.map((i) => ({
      "@type": "Question",
      name: i.q.trim(),
      acceptedAnswer: { "@type": "Answer", text: i.a.trim() },
    })),
  };
}

/** All JSON-LD documents a catalog page should carry, built from the backend's meta. */
export function jsonLdForMeta(siteUrl: string, meta: PageMeta): JsonLd[] {
  const docs: (JsonLd | null)[] = [breadcrumbJsonLd(siteUrl, meta.breadcrumbs)];
  const e = meta.entity;
  if (e && e.type === "Service") {
    docs.push(serviceJsonLd(siteUrl, { ...e, path: meta.path }));
  } else if (e) {
    docs.push(profilePageJsonLd(siteUrl, { ...e, path: meta.path }));
  }
  return docs.filter((d): d is JsonLd => d !== null);
}

/**
 * JSON for a <script type="application/ld+json"> body. `<` is escaped so a value such as
 * "</script>" in a profile cannot close the tag.
 */
export function serializeJsonLd(doc: JsonLd): string {
  return JSON.stringify(doc).replace(/</g, "\\u003c").replace(/\u2028|\u2029/g, "");
}
