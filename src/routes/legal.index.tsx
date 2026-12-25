/**
 * /legal — the public Legal & Privacy Center hub.
 *
 * A single entry point that links to every policy document, grouped by theme. The individual
 * documents are rendered by `LegalPage` from the `legalDocuments` content model. Documents still
 * pending counsel review are marked with a small "review" tag so nothing is presented as final.
 */
import { createFileRoute } from "@tanstack/react-router";
import { ArrowRight } from "lucide-react";

import { Breadcrumbs } from "@/components/marketing/breadcrumbs";
import { Container, PageHero, Section, SectionIntro, meta } from "@/components/marketing/page-kit";
import { CookieSettingsTrigger } from "@/components/consent/cookie-consent";
import { Badge } from "@/components/ui/badge";
import { legalDocuments } from "@/features/marketing/legal-documents";
import { useI18n } from "@/i18n/provider";
import { PublicShell } from "@/layouts/public-shell";

export const Route = createFileRoute("/legal/")({
  head: () =>
    meta(
      "Legal & Privacy Center — USAM",
      "Terms, privacy, cookies, AI & data use, payments, security and your data rights — all in one place.",
      { path: "/legal" },
    ),
  component: LegalCenterPage,
});

type DocRef = { key: keyof typeof legalDocuments; to: string };

const GROUPS: { heading: string; docs: DocRef[] }[] = [
  {
    heading: "Core",
    docs: [
      { key: "terms", to: "/legal/terms" },
      { key: "privacy", to: "/legal/privacy" },
      { key: "cookies", to: "/legal/cookies" },
      { key: "acceptable-use", to: "/legal/acceptable-use" },
      { key: "community", to: "/legal/community" },
    ],
  },
  {
    heading: "AI & data",
    docs: [
      { key: "ai-data-use", to: "/legal/ai-data-use" },
      { key: "data-rights", to: "/legal/data-rights" },
      { key: "security", to: "/legal/security" },
      { key: "subprocessors", to: "/legal/subprocessors" },
      { key: "international-transfers", to: "/legal/international-transfers" },
    ],
  },
  {
    heading: "Payments",
    docs: [
      { key: "payments-refunds", to: "/legal/payments-refunds" },
      { key: "payment-security", to: "/legal/payment-security" },
      { key: "payments", to: "/legal/payments" },
    ],
  },
  {
    heading: "By audience",
    docs: [
      { key: "provider-terms", to: "/legal/provider-terms" },
      { key: "business-terms", to: "/legal/business-terms" },
      { key: "candidate-privacy", to: "/legal/candidate-privacy" },
    ],
  },
];

function LegalCenterPage() {
  const { tr } = useI18n();

  return (
    <PublicShell>
      <PageHero
        eyebrow={tr("Legal & Privacy")}
        title={tr("Legal & Privacy Center")}
        body={tr(
          "Everything about how USAM operates, how we handle your data, and the choices you have — in one place.",
        )}
      >
        <div className="mt-6">
          <Breadcrumbs items={[{ label: tr("Home"), href: "/" }, { label: tr("Legal Center") }]} />
        </div>
      </PageHero>

      {GROUPS.map((group, i) => (
        <Section key={group.heading} muted={i % 2 === 1}>
          <SectionIntro title={tr(group.heading)} />
          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {group.docs.map(({ key, to }) => {
              const doc = legalDocuments[key];
              const review = (doc as { requiresLegalReview?: boolean }).requiresLegalReview === true;
              return (
                <a
                  key={key}
                  href={to}
                  className="group focus-ring flex h-full flex-col rounded-lg border border-border bg-card p-5 transition-colors hover:border-primary/40"
                >
                  <div className="flex items-start justify-between gap-2">
                    <h3 className="text-base font-semibold">{tr(doc.title)}</h3>
                    {review ? (
                      <Badge variant="outline" className="rounded-full border-transparent bg-warning/15 px-2 py-0.5 text-[10px] font-normal uppercase tracking-wide">
                        {tr("Review")}
                      </Badge>
                    ) : null}
                  </div>
                  <p className="mt-2 flex-1 text-sm leading-relaxed text-muted-foreground">
                    {tr(doc.intro)}
                  </p>
                  <span className="mt-4 inline-flex items-center gap-1 text-sm font-medium text-primary">
                    {tr("Read")}
                    <ArrowRight className="size-3.5 rtl:rotate-180" aria-hidden />
                  </span>
                </a>
              );
            })}
          </div>
        </Section>
      ))}

      <Section>
        <Container className="rounded-lg border border-border bg-card p-6 text-center">
          <h2 className="text-lg font-semibold">{tr("Manage your cookie choices")}</h2>
          <p className="mx-auto mt-2 max-w-lg text-sm text-muted-foreground">
            {tr(
              "You can review or change which optional cookies USAM may use at any time.",
            )}
          </p>
          <div className="mt-4">
            <CookieSettingsTrigger className="focus-ring inline-flex h-10 items-center justify-center rounded-md border border-input bg-background px-6 text-sm font-medium transition-colors hover:bg-accent" />
          </div>
        </Container>
      </Section>
    </PublicShell>
  );
}
