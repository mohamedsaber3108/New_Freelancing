/** Bilingual labels for the proposals page (kept apart from phrases.ts). */
export const proposalStatusLabel = {
  en: {
    draft: "Draft: not sent yet",
    sent: "Sent: waiting for the client",
    shortlisted: "Shortlisted by the client",
    not_selected: "The client chose another proposal",
    expired: "Expired: the client did not answer in time",
    withdrawn: "Withdrawn: the client no longer sees it",
    accepted: "Accepted by the client",
    rejected: "Declined by the client",
  },
  ar: {
    draft: "مسودة: لم تُرسل بعد",
    sent: "أُرسل: في انتظار العميل",
    shortlisted: "ضمن القائمة المختصرة لدى العميل",
    not_selected: "اختار العميل عرضًا آخر",
    expired: "انتهت المهلة: لم يرد العميل في الوقت المحدد",
    withdrawn: "مسحوب: لا يراه العميل",
    accepted: "قبله العميل",
    rejected: "رفضه العميل",
  },
} as const;

/** Bilingual action messages. "sent" and "withdrawn" show only after the server says so. */
export const proposalActionText = {
  en: {
    sending: "Sending…",
    withdrawing: "Withdrawing…",
    withdraw: "Withdraw proposal",
    sent: "Proposal sent. You will see it in the pipeline.",
    withdrawn: "Proposal withdrawn. The client no longer sees it.",
    sendFailed: "The proposal was not sent. It is still a draft. Please try again.",
    withdrawFailed: "The proposal was not withdrawn. Please try again.",
  },
  ar: {
    sending: "جارٍ الإرسال…",
    withdrawing: "جارٍ السحب…",
    withdraw: "سحب العرض",
    sent: "تم إرسال العرض. ستجده في مسار العمل.",
    withdrawn: "تم سحب العرض. لم يعد العميل يراه.",
    sendFailed: "لم يُرسل العرض. ما زال مسودة. حاول مرة أخرى.",
    withdrawFailed: "لم يُسحب العرض. حاول مرة أخرى.",
  },
} as const;

export function proposalStatusText(locale: "en" | "ar", status: string): string {
  const table: Record<string, string> = proposalStatusLabel[locale];
  return table[status] ?? status;
}
