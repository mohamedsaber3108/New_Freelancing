/**
 * Domain glossary: the one agreed wording for core marketplace terms, in English and Arabic.
 * Use it for new copy, and when adding phrases to phrases.ts, so a term is never translated two ways.
 * The Arabic matches what phrases.ts already uses for these words (checked by scripts/i18n-parity.test.mjs).
 *
 * Note: ESCROW_TERMINOLOGY_AUDIT.md records an open legal decision on whether the word "escrow" may
 * appear in user-facing English copy. This glossary does not settle it. It only fixes the Arabic term
 * ("الضمان") that existing screens already show.
 */
export type GlossaryKey = "escrow" | "milestone" | "proposal" | "contract" | "dispute";

type Entry = { singular: string; plural: string };
type Term = { en: Entry; ar: Entry };

export const glossary: Record<GlossaryKey, Term> = {
  escrow: {
    en: { singular: "escrow", plural: "escrow" },
    ar: { singular: "الضمان", plural: "الضمان" },
  },
  milestone: {
    en: { singular: "milestone", plural: "milestones" },
    ar: { singular: "المرحلة", plural: "المراحل" },
  },
  proposal: {
    en: { singular: "proposal", plural: "proposals" },
    ar: { singular: "العرض", plural: "العروض" },
  },
  contract: {
    en: { singular: "contract", plural: "contracts" },
    ar: { singular: "العقد", plural: "العقود" },
  },
  dispute: {
    en: { singular: "dispute", plural: "disputes" },
    ar: { singular: "النزاع", plural: "النزاعات" },
  },
};

/** The glossary word for `key` in `locale`. */
export function term(locale: "en" | "ar", key: GlossaryKey, form: "singular" | "plural" = "singular"): string {
  return glossary[key][locale][form];
}
