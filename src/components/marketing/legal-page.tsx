import { PageHero, Section } from "@/components/marketing/page-kit";
import { PublicShell } from "@/layouts/public-shell";
import { legalDocuments } from "@/features/marketing/content";

export function LegalPage({ docKey }: { docKey: keyof typeof legalDocuments }) {
  const doc = legalDocuments[docKey];
  return (
    <PublicShell>
      <PageHero eyebrow="Legal" title={doc.title} body={doc.intro} />
      <Section>
        <div className="grid gap-10 lg:grid-cols-[16rem_1fr]">
          <aside>
            <p className="text-xs uppercase tracking-[0.14em] text-muted-foreground">
              Last updated
            </p>
            <p className="mt-1 text-sm">{doc.updated}</p>
            <nav aria-label="On this page" className="mt-6 space-y-2">
              {doc.sections.map((section) => (
                <a
                  key={section.heading}
                  href={`#${section.heading.toLowerCase().replace(/\s+/g, "-")}`}
                  className="focus-ring block rounded text-sm text-muted-foreground hover:text-foreground"
                >
                  {section.heading}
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
                <h2 className="text-xl font-semibold tracking-[-0.02em]">{section.heading}</h2>
                <p className="mt-3 leading-relaxed text-muted-foreground">{section.body}</p>
              </section>
            ))}
            <p className="text-sm text-muted-foreground">
              This document is provided for the product preview and is not legal advice.
            </p>
          </article>
        </div>
      </Section>
    </PublicShell>
  );
}
