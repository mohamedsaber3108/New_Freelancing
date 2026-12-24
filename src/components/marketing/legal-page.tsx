import { PageHero, Section } from "@/components/marketing/page-kit";
import { useI18n } from "@/i18n/provider";
import { PublicShell } from "@/layouts/public-shell";
import { legalDocuments } from "@/features/marketing/legal-documents";
import { useLegalDocument } from "@/hooks/use-legal-document";

export function LegalPage({ docKey }: { docKey: keyof typeof legalDocuments }) {
  const { tr, locale } = useI18n();
  // Backend is the source of truth; static content is the safe fallback (never an empty page).
  const { doc, isLoading } = useLegalDocument(docKey);
  const requiresLegalReview = doc.requiresLegalReview;

  // Prefer an explicit Arabic title/intro when provided; otherwise translate via the dictionary.
  const title = locale === "ar" && doc.titleAr ? doc.titleAr : tr(doc.title);
  const intro = locale === "ar" && doc.introAr ? doc.introAr : tr(doc.intro);

  return (
    <PublicShell>
      <PageHero eyebrow={tr("Legal")} title={tr(title)} body={intro} />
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
            {doc.version ? (
              <>
                <p className="text-xs uppercase tracking-[0.14em] text-muted-foreground">
                  {tr("Version")}
                </p>
                <p className="mt-1 text-sm">{doc.version}</p>
              </>
            ) : null}
            {doc.effective ? (
              <>
                <p className="mt-4 text-xs uppercase tracking-[0.14em] text-muted-foreground">
                  {tr("Effective date")}
                </p>
                <p className="mt-1 text-sm">{doc.effective}</p>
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
          <article className="max-w-2xl space-y-8" aria-busy={isLoading}>
            {doc.sections.map((section) => {
              const heading =
                locale === "ar" && section.headingAr ? section.headingAr : tr(section.heading);
              const body = locale === "ar" && section.bodyAr ? section.bodyAr : tr(section.body);
              return (
                <section
                  key={section.heading}
                  id={section.heading.toLowerCase().replace(/\s+/g, "-")}
                >
                  <h2 className="text-xl font-semibold tracking-[-0.02em]">{tr(heading)}</h2>
                  <p className="mt-3 leading-relaxed text-muted-foreground">{tr(body)}</p>
                </section>
              );
            })}
            <p className="text-sm text-muted-foreground">
              {tr("This document is provided for the product preview and is not legal advice.")}
            </p>
          </article>
        </div>
      </Section>
    </PublicShell>
  );
}
