import type { FaqItem } from "@/components/seo/json-ld";

// Each answer repeats what the backend does. The source of every sentence is listed in
// docs/faq-sources.md, and a node test checks that the file lists every question here.
// No fee numbers: the active fee schedule sets them and the quote shows them. No cancellation
// period: the signed contract holds it.
export const pricingFaqs: FaqItem[] = [
  {
    q: "When am I charged?",
    a: "You pay for one milestone at a time. The first milestone is paid at checkout and the others are funded later. Funded money is held until the milestone is released.",
  },
  {
    q: "When is the money released to the provider?",
    a: "When you accept a milestone. If you do not respond after the provider submits it, it is accepted automatically after a set number of days. Asking for changes stops that timer, and so does a dispute.",
  },
  {
    q: "What if scope changes?",
    a: "Contracts say that scope changes are handled through written change orders.",
  },
  {
    q: "Can I cancel a milestone?",
    a: "Before work starts on a funded milestone, the client can cancel it and the full amount is refunded. After work has started, the contract you sign sets the terms, and a dispute or an agreed partial refund is possible.",
  },
  {
    q: "What fees will I see?",
    a: "The quote shows the platform fee and any taxes before you pay.",
  },
];
