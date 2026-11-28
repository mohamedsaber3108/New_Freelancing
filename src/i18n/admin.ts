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
    "admin.overview.lead": "A first live number from the staff API.",
    "admin.overview.count": "Total",
    "admin.overview.demo.title": "No live numbers in demo mode",
    "admin.overview.demo.body": "Connect the real API to see counts here.",
    "admin.overview.none.title": "No sections to count",
    "admin.overview.none.body": "Your role has no section with a staff list yet.",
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
    "admin.overview.lead": "أول رقم حقيقي من واجهة الموظفين.",
    "admin.overview.count": "الإجمالي",
    "admin.overview.demo.title": "لا أرقام حقيقية في الوضع التجريبي",
    "admin.overview.demo.body": "اربط الواجهة الحقيقية لترى الأعداد هنا.",
    "admin.overview.none.title": "لا أقسام للعد",
    "admin.overview.none.body": "دورك لا يملك قسمًا فيه قائمة موظفين بعد.",
  },
} as const satisfies Record<Locale, Record<string, string>>;

export type AdminMessageKey = keyof (typeof adminMessages)["en"];

/** Compile-time check: Arabic must carry every English key. */
export const adminArabicIsComplete: Record<AdminMessageKey, string> = adminMessages.ar;

export function useAdminT() {
  const { locale } = useI18n();
  return (key: AdminMessageKey): string => adminMessages[locale][key];
}
