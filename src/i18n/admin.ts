/**
 * Admin console strings (FRL-ADM-02). Kept apart from messages.ts and phrases.ts on purpose so the
 * admin work does not touch the shared translation files. Every key exists in both languages.
 */
import type { Locale } from "./messages";
import { useI18n } from "./provider";

export const adminMessages = {
  en: {
    "admin.title": "Admin console",
    "admin.skip": "Skip to admin content",
    "admin.nav.label": "Admin sections",
    "admin.nav.overview": "Overview",
    "admin.nav.users": "Users",
    "admin.nav.briefs": "Briefs",
    "admin.nav.contracts": "Contracts",
    "admin.nav.disputes": "Disputes",
    "admin.nav.audit": "Audit",
    "admin.menu.open": "Open menu",
    "admin.search": "Search pages",
    "admin.search.hint": "Ctrl K",
    "admin.palette.group": "Admin pages",
    "admin.env.label": "Environment",
    "admin.env.build": "Build",
    "admin.env.unknown": "unknown",
    "admin.env.demo": "Demo",
    "admin.env.demo.hint": "Demo data. Nothing here is live.",
    "admin.loading": "Checking your staff session",
    "admin.forbidden.title": "Staff access only",
    "admin.forbidden.body": "Your account does not have access to the admin console.",
    "admin.forbidden.home": "Back to my workspace",
    "admin.section.forbidden": "Your role does not include this section.",
    "admin.section.soon.title": "This page is built in a later step",
    "admin.section.soon.body": "The section is reserved. Its data screens come next.",
    "admin.overview.title": "Overview",
    "admin.overview.lead": "Live numbers from the staff API. Each card says how it is counted.",
    "admin.overview.demo.title": "No live numbers in demo mode",
    "admin.overview.demo.body": "Connect the real API to see counts here.",
    "admin.overview.empty.title": "No numbers returned",
    "admin.overview.empty.body": "The staff API answered with an empty list.",
    "admin.overview.loading": "Loading the numbers",
    "admin.overview.asof": "As of",
    "admin.overview.unavailable": "Not available",
    "admin.overview.none_held": "None held",
    "admin.overview.unavailable.hint": "The API gave no number for this card. It is not zero.",
    "admin.metric.open_briefs.title": "Open briefs",
    "admin.metric.open_briefs.def": "Client requests that are not draft and not closed.",
    "admin.metric.active_contracts.title": "Active contracts",
    "admin.metric.active_contracts.def": "Contract records with status active.",
    "admin.metric.open_disputes.title": "Open disputes",
    "admin.metric.open_disputes.def": "Disputes that are not resolved yet.",
    "admin.metric.verification_queue.title": "Verification queue",
    "admin.metric.verification_queue.def":
      "Verification cases with status pending, waiting for a staff decision.",
    "admin.metric.escrow_held.title": "Escrow held",
    "admin.metric.escrow_held.def":
      "Debits minus credits on the platform escrow ledger account. Read-only sum; no money moves.",
  },
  ar: {
    "admin.title": "لوحة الإدارة",
    "admin.skip": "انتقل إلى محتوى الإدارة",
    "admin.nav.label": "أقسام الإدارة",
    "admin.nav.overview": "نظرة عامة",
    "admin.nav.users": "المستخدمون",
    "admin.nav.briefs": "الطلبات",
    "admin.nav.contracts": "العقود",
    "admin.nav.disputes": "النزاعات",
    "admin.nav.audit": "سجل المراجعة",
    "admin.menu.open": "افتح القائمة",
    "admin.search": "ابحث في الصفحات",
    "admin.search.hint": "Ctrl K",
    "admin.palette.group": "صفحات الإدارة",
    "admin.env.label": "البيئة",
    "admin.env.build": "الإصدار",
    "admin.env.unknown": "غير معروف",
    "admin.env.demo": "تجريبي",
    "admin.env.demo.hint": "بيانات تجريبية. لا شيء هنا حقيقي.",
    "admin.loading": "نتحقق من جلسة الموظف",
    "admin.forbidden.title": "للموظفين فقط",
    "admin.forbidden.body": "حسابك لا يملك صلاحية دخول لوحة الإدارة.",
    "admin.forbidden.home": "العودة إلى مساحة عملي",
    "admin.section.forbidden": "دورك لا يشمل هذا القسم.",
    "admin.section.soon.title": "هذه الصفحة تُبنى في خطوة لاحقة",
    "admin.section.soon.body": "القسم محجوز. شاشات بياناته تأتي لاحقًا.",
    "admin.overview.title": "نظرة عامة",
    "admin.overview.lead": "أرقام حية من واجهة الموظفين. كل بطاقة تشرح كيف تُحسب.",
    "admin.overview.demo.title": "لا أرقام حقيقية في الوضع التجريبي",
    "admin.overview.demo.body": "اربط الواجهة الحقيقية لترى الأعداد هنا.",
    "admin.overview.empty.title": "لم تصل أي أرقام",
    "admin.overview.empty.body": "ردّت واجهة الموظفين بقائمة فارغة.",
    "admin.overview.loading": "نحمّل الأرقام",
    "admin.overview.asof": "حتى",
    "admin.overview.unavailable": "غير متاح",
    "admin.overview.none_held": "لا مبلغ محتجز",
    "admin.overview.unavailable.hint": "لم تعطِ الواجهة رقمًا لهذه البطاقة. وهو ليس صفرًا.",
    "admin.metric.open_briefs.title": "الطلبات المفتوحة",
    "admin.metric.open_briefs.def": "طلبات العملاء التي ليست مسودة وليست مغلقة.",
    "admin.metric.active_contracts.title": "العقود النشطة",
    "admin.metric.active_contracts.def": "سجلات العقود التي حالتها نشطة.",
    "admin.metric.open_disputes.title": "النزاعات المفتوحة",
    "admin.metric.open_disputes.def": "النزاعات التي لم تُحَل بعد.",
    "admin.metric.verification_queue.title": "طابور التحقق",
    "admin.metric.verification_queue.def": "حالات التحقق المعلّقة التي تنتظر قرار موظف.",
    "admin.metric.escrow_held.title": "الأموال المحتجزة في الضمان",
    "admin.metric.escrow_held.def":
      "المدين ناقص الدائن في حساب الضمان بدفتر المنصة. مجموع للقراءة فقط ولا تُنقل أموال.",
  },
} as const satisfies Record<Locale, Record<string, string>>;

export type AdminMessageKey = keyof (typeof adminMessages)["en"];

/** Compile-time check: Arabic must carry every English key. */
export const adminArabicIsComplete: Record<AdminMessageKey, string> = adminMessages.ar;

export function useAdminT() {
  const { locale } = useI18n();
  return (key: AdminMessageKey): string => adminMessages[locale][key];
}
