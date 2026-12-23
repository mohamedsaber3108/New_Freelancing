/**
 * Bilingual text of the Freelancer Pro purchase, the profile address and the first-proposal
 * review (Spec 10 tasks 10 and 11). `ar` must have exactly the keys of `en`.
 */
const en = {
  subscribe: "Subscribe",
  subscribing: "Subscribing…",
  perMonth: "Per month",
  perYear: "Per year",
  cancelPro: "Cancel Pro",
  cancelNote: "You keep Pro until the end of the period you paid for. You will not be billed again.",
  subscribed: "Freelancer Pro is on.",
  cancelled: "Pro will end at the end of the paid period.",
  profileUrlTitle: "Custom profile address",
  profileUrlLead: "Pick a short address for your public profile. The old address stops working once you change it.",
  profileUrlLabel: "Address",
  profileUrlSave: "Change address",
  slugFormat: "Use 3 to 40 lowercase letters or digits, with single hyphens between words.",
  slugReserved: "This address is reserved. Pick another.",
  slugSaved: "Your profile address is now",
  reviewTitle: "Peer review of your first proposal",
  reviewLead: "Optional and free. Someone who has delivered a project reads your cover letter and leaves a comment. They never see the client or your price.",
  reviewNone: "You can ask for a review once you have written your first proposal (at least 40 characters).",
  reviewAsk: "Ask for a review",
  reviewOpen: "Waiting for a reviewer.",
  reviewDone: "A reviewer left this comment:",
  reviewSent: "Review requested.",
  reviewerTitle: "Proposals waiting for your comment",
  reviewerNone: "No proposal is waiting for a review.",
  reviewerLetter: "Cover letter",
  reviewerComment: "Your comment (20 to 2000 characters)",
  reviewerSend: "Send comment",
  reviewerSent: "Thank you. Your comment was sent.",
  failed: "That did not work. Try again.",
};

const ar: Record<keyof typeof en, string> = {
  subscribe: "اشترك",
  subscribing: "جارٍ الاشتراك…",
  perMonth: "شهريًا",
  perYear: "سنويًا",
  cancelPro: "إلغاء Pro",
  cancelNote: "يبقى Pro معك حتى نهاية الفترة المدفوعة. لن تُحاسَب مرة أخرى.",
  subscribed: "تم تفعيل Freelancer Pro.",
  cancelled: "سينتهي Pro في نهاية الفترة المدفوعة.",
  profileUrlTitle: "عنوان مخصص لملفك",
  profileUrlLead: "اختر عنوانًا قصيرًا لملفك العام. يتوقف العنوان القديم عن العمل بعد التغيير.",
  profileUrlLabel: "العنوان",
  profileUrlSave: "تغيير العنوان",
  slugFormat: "استخدم من 3 إلى 40 حرفًا إنجليزيًا صغيرًا أو رقمًا، مع شرطة واحدة بين الكلمات.",
  slugReserved: "هذا العنوان محجوز. اختر غيره.",
  slugSaved: "عنوان ملفك الآن",
  reviewTitle: "مراجعة زميل لعرضك الأول",
  reviewLead: "اختيارية ومجانية. يقرأ شخص سلّم مشروعًا من قبل خطابك التعريفي ويترك تعليقًا. لا يرى العميل ولا سعرك.",
  reviewNone: "يمكنك طلب مراجعة بعد كتابة عرضك الأول (40 حرفًا على الأقل).",
  reviewAsk: "اطلب مراجعة",
  reviewOpen: "بانتظار مراجع.",
  reviewDone: "ترك المراجع هذا التعليق:",
  reviewSent: "تم طلب المراجعة.",
  reviewerTitle: "عروض تنتظر تعليقك",
  reviewerNone: "لا يوجد عرض ينتظر مراجعة.",
  reviewerLetter: "الخطاب التعريفي",
  reviewerComment: "تعليقك (من 20 إلى 2000 حرف)",
  reviewerSend: "إرسال التعليق",
  reviewerSent: "شكرًا. تم إرسال تعليقك.",
  failed: "لم تنجح العملية. حاول مرة أخرى.",
};

export const growthText = { en, ar } as const;
export type GrowthText = Record<keyof typeof en, string>;

export function growthFor(locale: string): GrowthText {
  return locale === "ar" ? growthText.ar : growthText.en;
}
