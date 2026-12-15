/**
 * Bilingual text of the public help centre and the homepage numbers (Spec 12 task 8).
 * `ar` must have exactly the keys of `en`.
 */
const en = {
  eyebrow: "Help centre",
  title: "Answers, without the run-around.",
  body: "Search the guides, or contact us and a person will pick it up.",
  searchLabel: "Search help articles",
  browse: "Browse by topic",
  noMatch: "No articles match that search",
  noMatchBody: "Try a different term, or contact support directly.",
  emptyTitle: "No help articles are published yet",
  emptyBody: "Our guides are being written by the support team. Contact support and a person will answer.",
  loadFailed: "The help articles could not be loaded.",
  stillStuck: "Still stuck?",
  stillStuckBody: "Support answers within one business day, faster on active engagements.",
  contact: "Contact support",
  status: "Platform status",
  back: "All help articles",
  notTranslated: "This article is not available in Arabic yet. It is shown in English.",
  notFound: "This article was not found",
  notFoundBody: "It may have been unpublished. Search the help centre instead.",
  updated: "Published",
  metricsTitle: "On the platform today",
  metricsLead: "Real counts from the platform database. A number appears only when it is large enough to mean something.",
  published_services: "Published services",
  verified_providers: "Verified providers",
  milestones_released: "Milestones released",
  asOf: "as of",
};

const ar: Record<keyof typeof en, string> = {
  eyebrow: "مركز المساعدة",
  title: "إجابات مباشرة، بلا لف ودوران.",
  body: "ابحث في الأدلة، أو تواصل معنا وسيتولى شخص الرد عليك.",
  searchLabel: "ابحث في مقالات المساعدة",
  browse: "تصفح حسب الموضوع",
  noMatch: "لا توجد مقالات تطابق بحثك",
  noMatchBody: "جرّب كلمة أخرى، أو تواصل مع الدعم مباشرة.",
  emptyTitle: "لم تُنشر مقالات مساعدة بعد",
  emptyBody: "يكتب فريق الدعم الأدلة الآن. تواصل مع الدعم وسيرد عليك شخص.",
  loadFailed: "تعذّر تحميل مقالات المساعدة.",
  stillStuck: "ما زلت عالقًا؟",
  stillStuckBody: "يرد الدعم خلال يوم عمل واحد، وأسرع في المشاريع الجارية.",
  contact: "تواصل مع الدعم",
  status: "حالة المنصة",
  back: "كل مقالات المساعدة",
  notTranslated: "هذه المقالة غير متاحة بالعربية بعد، وتظهر بالإنجليزية.",
  notFound: "لم نجد هذه المقالة",
  notFoundBody: "ربما أُلغي نشرها. ابحث في مركز المساعدة بدلًا من ذلك.",
  updated: "تاريخ النشر",
  metricsTitle: "على المنصة اليوم",
  metricsLead: "أعداد حقيقية من قاعدة بيانات المنصة. لا يظهر الرقم إلا إذا كان كبيرًا بما يكفي ليكون له معنى.",
  published_services: "خدمات منشورة",
  verified_providers: "مقدّمو خدمة موثّقون",
  milestones_released: "مراحل أُفرج عن مالها",
  asOf: "حتى",
};

export const helpText = { en, ar } as const;
export type HelpText = Record<keyof typeof en, string>;

export function helpFor(locale: string): HelpText {
  return locale === "ar" ? helpText.ar : helpText.en;
}
