/** Bilingual labels for the proposals page (kept apart from phrases.ts). */
export const proposalStatusLabel = {
  en: {
    draft: "Draft: not sent yet",
    sent: "Sent: waiting for the client",
    withdrawn: "Withdrawn: the client no longer sees it",
    accepted: "Accepted by the client",
    rejected: "Declined by the client",
  },
  ar: {
    draft: "مسودة: لم تُرسل بعد",
    sent: "أُرسل: في انتظار العميل",
    withdrawn: "مسحوب: لا يراه العميل",
    accepted: "قبله العميل",
    rejected: "رفضه العميل",
  },
} as const;

export function proposalStatusText(locale: "en" | "ar", status: string): string {
  const table: Record<string, string> = proposalStatusLabel[locale];
  return table[status] ?? status;
}
