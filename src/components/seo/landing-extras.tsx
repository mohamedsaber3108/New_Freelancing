/**
 * Extra blocks on /hire/$skill/$city (Spec 15 task 4, req 2.2): price statistics and help-centre
 * FAQs. Both come from the landing API. Nothing is typed in here.
 *
 * - Prices show only for rows the API sends (at least `minSample` accepted proposals behind each).
 *   Below that the block says there is not enough data and shows no figure.
 * - The FAQPage JSON-LD is written next to the visible questions, from the same text in the same
 *   language, and only when at least one FAQ renders.
 */
import { Card } from "@/components/ui/card";
import { MoneyAmount } from "@/design-system/money-amount";
import { Panel } from "@/design-system/primitives";
import { useI18n } from "@/i18n/provider";

import { faqPageJsonLd, serializeJsonLd, type FaqItem } from "./json-ld";
import type { LandingFaq, LandingPriceStats as PriceStats } from "./seo-api";

/** The questions to show, in the active language; Arabic falls back to English per item. */
export function faqItemsFor(
  faqs: LandingFaq[] | null | undefined,
  locale: string,
): (FaqItem & { slug: string })[] {
  const ar = locale === "ar";
  return (faqs ?? [])
    .map((f) => ({
      slug: f.slug,
      q: (ar && f.questionAr.trim() ? f.questionAr : f.questionEn).trim(),
      a: (ar && f.answerAr.trim() ? f.answerAr : f.answerEn).trim(),
    }))
    .filter((f) => f.q && f.a);
}

const SCOPE_LABEL: Record<string, string> = {
  small: "Small request",
  medium: "Medium request",
  large: "Large request",
};

export function LandingPriceStats({
  stats,
  city,
}: {
  stats: PriceStats | null | undefined;
  city: string;
}) {
  const { tr } = useI18n();
  if (!stats) return null;
  return (
    <Panel className="space-y-3" data-testid="landing-price-stats">
      <h2 className="text-lg font-semibold">{tr("What similar work costs")}</h2>
      {stats.available ? (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <caption className="sr-only">{tr("What similar work costs")}</caption>
            <thead>
              <tr className="text-xs text-muted-foreground">
                <th scope="col" className="py-1 text-start font-medium">
                  {tr("Size of request")}
                </th>
                <th scope="col" className="py-1 text-end font-medium">
                  {tr("Lower quarter")}
                </th>
                <th scope="col" className="py-1 text-end font-medium">
                  {tr("Median")}
                </th>
                <th scope="col" className="py-1 text-end font-medium">
                  {tr("Upper quarter")}
                </th>
                <th scope="col" className="py-1 text-end font-medium">
                  {tr("Accepted proposals")}
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {stats.rows.map((r) => (
                <tr key={`${r.currency}-${r.scope}`}>
                  <th scope="row" className="py-2 text-start font-medium">
                    {tr(SCOPE_LABEL[r.scope] ?? r.scope)} · <bdi>{r.currency}</bdi>
                  </th>
                  <td className="py-2 text-end">
                    <MoneyAmount
                      amount={Number(r.p25)}
                      currency={r.currency}
                      maximumFractionDigits={0}
                    />
                  </td>
                  <td className="py-2 text-end">
                    <MoneyAmount
                      amount={Number(r.p50)}
                      currency={r.currency}
                      maximumFractionDigits={0}
                    />
                  </td>
                  <td className="py-2 text-end">
                    <MoneyAmount
                      amount={Number(r.p75)}
                      currency={r.currency}
                      maximumFractionDigits={0}
                    />
                  </td>
                  <td className="py-2 text-end tabular-nums">{r.sample}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="text-sm text-muted-foreground">
          {tr("Not enough accepted proposals yet to show prices.")}
        </p>
      )}
      <p className="text-xs text-muted-foreground">
        {tr(
          "Prices are what clients accepted on USAM for this kind of work. They are not limited to",
        )}{" "}
        <bdi>{city}</bdi>
        {". "}
        {tr("A row appears only when enough proposals back it.")}
      </p>
    </Panel>
  );
}

export function LandingFaqs({ faqs }: { faqs: LandingFaq[] | null | undefined }) {
  const { tr, locale } = useI18n();
  const items = faqItemsFor(faqs, locale);
  if (items.length === 0) return null;
  const doc = faqPageJsonLd(items);
  return (
    <section aria-labelledby="landing-faq-title" className="space-y-3" data-testid="landing-faqs">
      <h2 id="landing-faq-title" className="text-lg font-semibold">
        {tr("Questions people ask")}
      </h2>
      <dl className="space-y-3">
        {items.map((f) => (
          <Card key={f.slug} className="rounded-lg p-4 shadow-none">
            <dt className="font-medium">{f.q}</dt>
            <dd className="mt-1 text-sm text-muted-foreground">{f.a}</dd>
          </Card>
        ))}
      </dl>
      {doc ? (
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: serializeJsonLd(doc) }}
        />
      ) : null}
    </section>
  );
}
