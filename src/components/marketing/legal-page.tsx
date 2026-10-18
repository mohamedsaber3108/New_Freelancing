import { PageHero, Section } from "@/components/marketing/page-kit";
import { useI18n } from "@/i18n/provider";
import { PublicShell } from "@/layouts/public-shell";
import { legalDocuments } from "@/features/marketing/content";

/** Optional bilingual + versioning fields a legal document may carry. */
type LegalDocExtras = {
  requiresLegalReview?: boolean;
  titleAr?: string;
  introAr?: string;
  version?: string;
  effective?: string;
};

export function LegalPage({ docKey }: { docKey: keyof typeof legalDocuments }) {
  const { tr, locale } = useI18n();
  const doc = legalDocuments[docKey];
  const extras = doc as LegalDocExtras;
  const requiresLegalReview = extras.requiresLegalReview === true;

  // Prefer an explicit Arabic title/intro when provided; otherwise translate via the dictionary.
  const title = locale === "ar" && extras.titleAr ? extras.titleAr : tr(doc.title);
  const intro = locale === "ar" && extras.introAr ? extras.introAr : tr(doc.intro);

  return (
    <PublicShell>
      <PageHero eyebrow={tr("Legal")} title={title} body={intro} />
      <Section>
        {requiresLegalReview ? (
          <div
            role="note"
            className="mb-8 rounded-lg border border-warning/40 bg-warning/10 p-4 text-sm text-foreground"
          >
            <p className="font-semibold">{tr("Draft — requires legal review")}</p>
            <p className="mt-1 text-muted-foreground">
              {tr(
                "This document is a product-copy draft. Final wording, the responsible legal entity, named providers, retention periods and jurisdiction-specific terms must be confirmed by counsel before publication. It is not legal advice.",
              )}
            </p>
          </div>
        ) : null}
        <div className="grid gap-10 lg:grid-cols-[16rem_1fr]">
          <aside>
            {extras.version ? (
              <>
                <p className="text-xs uppercase tracking-[0.14em] text-muted-foreground">
                  {tr("Version")}
                </p>
                <p className="mt-1 text-sm">{extras.version}</p>
              </>
            ) : null}
            {extras.effective ? (
              <>
                <p className="mt-4 text-xs uppercase tracking-[0.14em] text-muted-foreground">
                  {tr("Effective date")}
                </p>
                <p className="mt-1 text-sm">{extras.effective}</p>
              </>
            ) : null}
            <p className="mt-4 text-xs uppercase tracking-[0.14em] text-muted-foreground">
              {tr("Last updated")}
            </p>
            <p className="mt-1 text-sm">{doc.updated}</p>
            <nav aria-label={tr("On this page")} className="mt-6 space-y-2">
              {doc.sections.map((section) => (
                <a
                  key={section.heading}
                  href={`#${section.heading.toLowerCase().replace(/\s+/g, "-")}`}
                  className="focus-ring block rounded text-sm text-muted-foreground hover:text-foreground"
                >
                  {tr(section.heading)}
                </a>
              ))}
            </nav>
          </aside>
          <article className="max-w-2xl space-y-8">
            {doc.sections.map((section) => (
              <section
                key={section.heading}
                id={section.heading.toLowerCase().replace(/\s+/g, "-")}
              >
                <h2 className="text-xl font-semibold tracking-[-0.02em]">{tr(section.heading)}</h2>
                <p className="mt-3 leading-relaxed text-muted-foreground">{tr(section.body)}</p>
              </section>
            ))}
            <p className="text-sm text-muted-foreground">
              {tr("This document is provided for the product preview and is not legal advice.")}
            </p>
          </article>
        </div>
      </Section>
    </PublicShell>
  );
}
