/**
 * Title, description and card label of the catalog list pages, in English and Arabic. Pure data,
 * no imports, so the page head (catalog-head.ts), the generated card route (og.$kind.$ident.tsx)
 * and the node tests read the same text.
 */
type Text = { title: string; description: string; label: string };

export type ListMetaEntry = { path: string; en: Text; ar: Text };

export const LIST_META = {
  talent: {
    path: "/talent",
    en: {
      title: "Talent — freelancers, specialists and experts, matched to your problem",
      description:
        "Browse verified independent professionals matched on the problem you need solved, with explained reasoning and proof of past outcomes.",
      label: "Talent",
    },
    ar: {
      title: "الكفاءات: مستقلون ومتخصصون وخبراء يناسبون مشكلتك",
      description:
        "تصفح محترفين مستقلين موثقين يُختارون حسب المشكلة التي تريد حلها، مع شرح سبب الاختيار ودليل على نتائج سابقة.",
      label: "الكفاءات",
    },
  },
  services: {
    path: "/services",
    en: {
      title: "Services — fixed-scope work with a defined outcome",
      description:
        "Compare productised services with packages, delivery time, verification and proof, ranked against the outcome you need.",
      label: "Services",
    },
    ar: {
      title: "الخدمات: عمل بنطاق ثابت ونتيجة محددة",
      description:
        "قارن الخدمات الجاهزة بباقاتها ومدة تسليمها وتوثيقها وأدلتها، مرتبة حسب النتيجة التي تحتاجها.",
      label: "الخدمات",
    },
  },
  solutions: {
    path: "/solutions",
    en: {
      title: "Solutions — outcome programmes for a named problem",
      description:
        "Browse end-to-end solutions that start from a problem statement and end at a verified outcome, with team, timeline, budget and risk shown up front.",
      label: "Solutions",
    },
    ar: {
      title: "الحلول: برامج متكاملة لمشكلة محددة",
      description:
        "تصفح حلولًا متكاملة تبدأ من وصف المشكلة وتنتهي بنتيجة موثقة، مع عرض الفريق والجدول الزمني والميزانية والمخاطر من البداية.",
      label: "الحلول",
    },
  },
  teams: {
    path: "/teams",
    en: {
      title: "Teams — assembled squads with one accountable lead",
      description:
        "Find delivery squads with roles, capacity, availability, skills and past work, matched to the outcome you need.",
      label: "Teams",
    },
    ar: {
      title: "الفِرق: فرق عمل جاهزة بقائد واحد مسؤول",
      description:
        "اعثر على فرق تنفيذ بأدوارها وطاقتها وتوفرها ومهاراتها وأعمالها السابقة، تناسب النتيجة التي تحتاجها.",
      label: "الفِرق",
    },
  },
  experts: {
    path: "/experts",
    en: {
      title: "Experts — diagnosis and second opinions on demand",
      description:
        "Book specialists for consultations and diagnosis, with specialty, experience, consultation rate, availability and rating shown before you book.",
      label: "Experts",
    },
    ar: {
      title: "الخبراء: تشخيص ورأي ثانٍ عند الطلب",
      description:
        "احجز متخصصين للاستشارة والتشخيص، مع عرض التخصص والخبرة وسعر الاستشارة والتوفر والتقييم قبل الحجز.",
      label: "الخبراء",
    },
  },
  categories: {
    path: "/categories",
    en: {
      title: "Categories — every discipline on the platform",
      description:
        "Browse talent, services, solutions and teams by discipline, from engineering and data to growth, commerce and advisory.",
      label: "Categories",
    },
    ar: {
      title: "التصنيفات: كل التخصصات على المنصة",
      description:
        "تصفح الكفاءات والخدمات والحلول والفرق حسب التخصص، من الهندسة والبيانات إلى النمو والتجارة والاستشارات.",
      label: "التصنيفات",
    },
  },
} satisfies Record<string, ListMetaEntry>;

/** Card label for an entity page, by the API's `kind`. */
export const ENTITY_LABEL: Record<string, { en: string; ar: string }> = {
  talent: { en: "Talent", ar: "الكفاءات" },
  service: { en: "Service", ar: "خدمة" },
  solution: { en: "Solution", ar: "حل" },
  team: { en: "Team", ar: "فريق" },
  expert: { en: "Expert", ar: "خبير" },
};
