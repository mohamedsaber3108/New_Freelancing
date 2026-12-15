import type { FaqItem } from "@/components/seo/json-ld";

// Answers repeat what the contract and checkout already say. No fee numbers here: the quote
// shows the fee and taxes before anyone funds a project. The cancellation answer names no notice
// period because no policy text in the repo sets one; the signed contract holds the terms.
export const pricingFaqs: FaqItem[] = [
  {
    q: "When am I charged?",
    a: "You fund the project before work starts. The money is held, and released milestone by milestone after you accept the work.",
  },
  {
    q: "What if scope changes?",
    a: "Scope changes are written down as a change order. Nothing changes silently.",
  },
  {
    q: "Can I cancel mid-engagement?",
    a: "The contract you sign sets the cancellation terms. Read them before you sign.",
  },
  {
    q: "What fees will I see?",
    a: "The quote shows the platform fee and any taxes before you fund. Nothing is charged before you fund.",
  },
];
