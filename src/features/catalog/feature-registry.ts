/**
 * USAM Freelancing — Feature Registry (single source of truth).
 *
 * Every major, actually-implemented feature of this platform is described here once. This
 * registry powers:
 *   - the public Features / Explore discovery page (`/features`, `/explore`),
 *   - cross-platform discoverability (nav, footer, related-feature sections),
 *   - the USAM Master Ecosystem integration catalogue (docs/archive/USAM-MASTER-FEATURE-LINKS.md + .json),
 *     which is generated to match this file.
 *
 * Rules this registry follows (do not break them):
 *   - Only real, implemented destinations. No invented features, metrics, or capabilities.
 *   - `overviewPath` is a PUBLIC page explaining the feature (safe to link from anywhere).
 *   - `appPath` is the DIRECT application deep link (may require auth — see `access`).
 *   - `status` reflects actual implementation depth, honestly.
 *   - All paths are root-relative so they work behind any domain; the Master catalogue
 *     prepends the production origin.
 */

import {
  BadgeCheck,
  Bot,
  Briefcase,
  Building2,
  Compass,
  FileSignature,
  FolderKanban,
  Handshake,
  Landmark,
  LayoutGrid,
  Layers,
  LineChart,
  Search,
  ShieldCheck,
  Sparkles,
  Store,
  Target,
  Users,
  Wallet,
} from "lucide-react";
import type { ComponentType } from "react";

/** How a user reaches/uses the feature. */
export type FeatureAccess =
  | "public" // usable without an account
  | "auth" // requires sign-in
  | "auth+role" // requires sign-in and a specific role
  | "auth+org"; // requires sign-in and an organization/workspace

/** Honest implementation status. */
export type FeatureStatus = "live" | "beta" | "planned" | "unavailable";

/** Grouping by the user's goal (how the Explore page and Master categories are organized). */
export type FeatureCategoryId =
  | "discover" // find the right way to get work done
  | "hire" // buyers: hire talent, buy services, assemble teams
  | "deliver" // run the work to a verified outcome
  | "sell" // providers: win work and grow a business
  | "organization" // business & enterprise controls
  | "trust"; // money, verification, protection

export interface FeatureCategory {
  id: FeatureCategoryId;
  /** English + Arabic labels. */
  label: string;
  labelAr: string;
  description: string;
  descriptionAr: string;
  icon: ComponentType<{ className?: string }>;
}

export interface FeatureEntry {
  /** Stable, permanent identifier used by the Master Ecosystem. Never rename. */
  id: string;
  name: string;
  nameAr: string;
  /** Short, accurate descriptions (one sentence). */
  description: string;
  descriptionAr: string;
  category: FeatureCategoryId;
  /** Who the feature is primarily for. */
  audience: Array<"client" | "freelancer" | "business" | "enterprise" | "everyone">;
  icon: ComponentType<{ className?: string }>;
  /** Public overview/explanation page (always safe to link). */
  overviewPath: string;
  /** Direct application deep link (honors `access`). */
  appPath: string;
  access: FeatureAccess;
  /** Specific role, when access is "auth+role". */
  requiredRole?: string;
  status: FeatureStatus;
  /** Related feature IDs for "next step" sections. */
  related: string[];
  /** Honest limitation note, when relevant. */
  note?: string;
}

export const FEATURE_CATEGORIES: FeatureCategory[] = [
  {
    id: "discover",
    label: "Discover",
    labelAr: "اكتشف",
    description: "Start from the problem and let AI route it to the right way to solve it.",
    descriptionAr: "ابدأ من المشكلة ودع الذكاء الاصطناعي يوجّهها إلى الطريقة الأنسب لحلّها.",
    icon: Compass,
  },
  {
    id: "hire",
    label: "Hire & buy",
    labelAr: "وظّف واشترِ",
    description: "Hire vetted talent, buy packaged services, or assemble a delivery team.",
    descriptionAr: "وظّف كفاءات موثّقة، أو اشترِ خدمات مُجهّزة، أو كوّن فريق تسليم.",
    icon: Store,
  },
  {
    id: "deliver",
    label: "Deliver",
    labelAr: "نفّذ وسلّم",
    description: "Run the work to a verified outcome: milestones, contracts, and QA.",
    descriptionAr: "أدِر العمل حتى نتيجة موثّقة: مراحل وعقود وضبط جودة.",
    icon: FolderKanban,
  },
  {
    id: "sell",
    label: "Sell & grow",
    labelAr: "اعرض ونمِّ",
    description: "For providers: win the right work and run the business, not just the task.",
    descriptionAr: "للمزوّدين: اربح العمل المناسب وأدِر عملك، لا المهمة فقط.",
    icon: Briefcase,
  },
  {
    id: "organization",
    label: "For organizations",
    labelAr: "للمنظمات",
    description: "Business and enterprise controls: vendors, procurement, spend, compliance.",
    descriptionAr: "أدوات الشركات والمؤسسات: المورّدون والمشتريات والإنفاق والامتثال.",
    icon: Building2,
  },
  {
    id: "trust",
    label: "Money & trust",
    labelAr: "المال والثقة",
    description: "Escrow-funded work, verification tiers, and transparent protection.",
    descriptionAr: "عمل ممول عبر الضمان، ومستويات توثيق، وحماية شفّافة.",
    icon: ShieldCheck,
  },
];

/**
 * The features. Ordered roughly by the primary user journey.
 * overviewPath points to a public explanation; appPath to the live destination.
 */
export const FEATURES: FeatureEntry[] = [
  // ── Discover ──────────────────────────────────────────────────────────────
  {
    id: "dalel-ai-guide",
    name: "Dalel — AI guide",
    nameAr: "دليل — المرشد الذكي",
    description:
      "Describe a goal in one sentence; Dalel turns it into a structured brief and shows the ways to deliver it.",
    descriptionAr:
      "صِف هدفك في جملة واحدة؛ يحوّله «دليل» إلى موجز منظّم ويعرض لك طرق تنفيذه.",
    category: "discover",
    audience: ["everyone"],
    icon: Bot,
    overviewPath: "/dalel",
    appPath: "/dalel",
    access: "public",
    status: "live",
    related: ["ai-discovery", "explainable-matching"],
    note: "General questions are open to everyone; questions about your own work require sign-in.",
  },
  {
    id: "ai-discovery",
    name: "AI discovery",
    nameAr: "الاكتشاف الذكي",
    description:
      "One problem, every way to solve it: compare talent, services, solutions and teams side by side.",
    descriptionAr:
      "مشكلة واحدة وكل طرق حلّها: قارن بين الكفاءات والخدمات والحلول والفِرق جنبًا إلى جنب.",
    category: "discover",
    audience: ["everyone"],
    icon: Compass,
    overviewPath: "/explore",
    appPath: "/discover",
    access: "public",
    status: "live",
    related: ["dalel-ai-guide", "unified-search"],
  },
  {
    id: "unified-search",
    name: "Unified search",
    nameAr: "البحث الموحّد",
    description: "Search talent, services, solutions and teams from one place with filters.",
    descriptionAr: "ابحث في الكفاءات والخدمات والحلول والفِرق من مكان واحد مع عوامل تصفية.",
    category: "discover",
    audience: ["everyone"],
    icon: Search,
    overviewPath: "/explore",
    appPath: "/search",
    access: "public",
    status: "live",
    related: ["ai-discovery", "browse-categories"],
  },
  {
    id: "browse-categories",
    name: "Browse by category",
    nameAr: "التصفّح حسب التصنيف",
    description: "Explore the full catalogue organized by category and need.",
    descriptionAr: "استكشف الكتالوج الكامل مرتبًا حسب التصنيف والحاجة.",
    category: "discover",
    audience: ["everyone"],
    icon: LayoutGrid,
    overviewPath: "/categories",
    appPath: "/categories",
    access: "public",
    status: "live",
    related: ["unified-search", "hire-talent"],
  },

  // ── Hire & buy ──────────────────────────────────────────────────────────────
  {
    id: "hire-talent",
    name: "Hire talent",
    nameAr: "توظيف الكفاءات",
    description: "Browse and hire verified freelancers and specialists, matched to your problem.",
    descriptionAr: "تصفّح ووظّف مستقلّين ومتخصصين موثّقين، مطابَقين لمشكلتك.",
    category: "hire",
    audience: ["client", "business", "enterprise"],
    icon: Users,
    overviewPath: "/talent",
    appPath: "/talent",
    access: "public",
    status: "live",
    related: ["explainable-matching", "buy-services", "escrow-funding"],
  },
  {
    id: "buy-services",
    name: "Packaged services",
    nameAr: "الخدمات المُجهّزة",
    description: "Buy fixed-scope, fixed-price services with a clear deliverable.",
    descriptionAr: "اشترِ خدمات بنطاق وسعر ثابتين ومُخرج واضح.",
    category: "hire",
    audience: ["client", "business"],
    icon: Store,
    overviewPath: "/services",
    appPath: "/services",
    access: "public",
    status: "live",
    related: ["hire-talent", "build-solutions"],
  },
  {
    id: "build-solutions",
    name: "Solutions",
    nameAr: "الحلول",
    description: "Multi-part outcomes composed of the roles, scope, timeline and price up front.",
    descriptionAr: "نتائج متعددة الأجزاء محدّدة الأدوار والنطاق والجدول والسعر مسبقًا.",
    category: "hire",
    audience: ["client", "business", "enterprise"],
    icon: Layers,
    overviewPath: "/solutions",
    appPath: "/solutions",
    access: "public",
    status: "live",
    related: ["assemble-teams", "buy-services"],
  },
  {
    id: "assemble-teams",
    name: "Teams",
    nameAr: "الفِرق",
    description: "Hire assembled squads that are ready to start as one unit.",
    descriptionAr: "وظّف فِرقًا مُجهّزة جاهزة للبدء كوحدة واحدة.",
    category: "hire",
    audience: ["business", "enterprise", "client"],
    icon: Users,
    overviewPath: "/teams",
    appPath: "/teams",
    access: "public",
    status: "live",
    related: ["build-solutions", "hire-talent"],
  },
  {
    id: "book-experts",
    name: "Expert consultations",
    nameAr: "استشارات الخبراء",
    description: "Book short advisory sessions with senior experts and get an outcome record.",
    descriptionAr: "احجز جلسات استشارية قصيرة مع كبار الخبراء واحصل على سجلّ نتيجة.",
    category: "hire",
    audience: ["everyone"],
    icon: Sparkles,
    overviewPath: "/experts",
    appPath: "/experts",
    access: "public",
    status: "live",
    related: ["hire-talent", "dalel-ai-guide"],
  },
  {
    id: "explainable-matching",
    name: "Explainable matching",
    nameAr: "المطابقة القابلة للتفسير",
    description:
      "See why each provider is ranked — score, confidence, risk and the reasons behind the match.",
    descriptionAr:
      "اعرف سبب ترتيب كل مزوّد — الدرجة والثقة والمخاطرة والأسباب وراء المطابقة.",
    category: "hire",
    audience: ["client", "business", "enterprise"],
    icon: Target,
    overviewPath: "/how-it-works",
    appPath: "/discover/matches",
    access: "public",
    status: "live",
    related: ["ai-discovery", "hire-talent"],
  },

  // ── Deliver ──────────────────────────────────────────────────────────────
  {
    id: "project-delivery",
    name: "Project delivery",
    nameAr: "تسليم المشاريع",
    description: "Run projects with milestones, tasks, deliverables, QA and an activity trail.",
    descriptionAr: "أدِر المشاريع بالمراحل والمهام والمُخرجات وضبط الجودة وسجلّ النشاط.",
    category: "deliver",
    audience: ["client", "freelancer", "business"],
    icon: FolderKanban,
    overviewPath: "/how-it-works",
    appPath: "/client/projects",
    access: "auth",
    status: "live",
    related: ["contracts", "escrow-funding", "disputes"],
    note: "The exact dashboard depends on your role (client, freelancer, business, enterprise).",
  },
  {
    id: "contracts",
    name: "Contracts",
    nameAr: "العقود",
    description: "Versioned, signed contract records tied to the work and its milestones.",
    descriptionAr: "سجلّات عقود موقّعة ومُصدَّرة بإصدارات، مرتبطة بالعمل ومراحله.",
    category: "deliver",
    audience: ["client", "freelancer", "business", "enterprise"],
    icon: FileSignature,
    overviewPath: "/how-it-works",
    appPath: "/contracts",
    access: "auth",
    status: "live",
    related: ["project-delivery", "escrow-funding"],
  },
  {
    id: "messaging",
    name: "Messaging",
    nameAr: "المراسلة",
    description: "Keep conversations attached to the work in one place.",
    descriptionAr: "اجعل المحادثات مرتبطة بالعمل في مكان واحد.",
    category: "deliver",
    audience: ["everyone"],
    icon: Handshake,
    overviewPath: "/how-it-works",
    appPath: "/messages",
    access: "auth",
    status: "beta",
    related: ["project-delivery"],
    note: "Messaging is tied to projects; a dedicated real-time inbox is still maturing.",
  },

  // ── Sell & grow ──────────────────────────────────────────────────────────────
  {
    id: "freelancer-workspace",
    name: "Freelancer workspace",
    nameAr: "مساحة عمل المستقل",
    description:
      "Run your freelance business: opportunities, proposals, clients, earnings and growth.",
    descriptionAr: "أدِر عملك المستقل: الفرص والعروض والعملاء والأرباح والنمو.",
    category: "sell",
    audience: ["freelancer"],
    icon: Briefcase,
    overviewPath: "/for-freelancers",
    appPath: "/freelancer",
    access: "auth+role",
    requiredRole: "freelancer",
    status: "live",
    related: ["list-services", "freelancer-ai-agent", "earnings-payouts"],
  },
  {
    id: "list-services",
    name: "Offer services",
    nameAr: "اعرض خدماتك",
    description: "Create and manage packaged services buyers can purchase directly.",
    descriptionAr: "أنشئ وأدِر خدمات مُجهّزة يمكن للمشترين شراؤها مباشرة.",
    category: "sell",
    audience: ["freelancer"],
    icon: Store,
    overviewPath: "/for-freelancers",
    appPath: "/freelancer/services",
    access: "auth+role",
    requiredRole: "freelancer",
    status: "live",
    related: ["freelancer-workspace", "buy-services"],
  },
  {
    id: "freelancer-ai-agent",
    name: "Freelancer AI agent",
    nameAr: "وكيل المستقل الذكي",
    description:
      "Dalel ranks the open opportunities against your profile and capacity, and drafts the next step.",
    descriptionAr:
      "يرتّب «دليل» الفرص المتاحة وفق ملفك وطاقتك، ويصيغ لك الخطوة التالية.",
    category: "sell",
    audience: ["freelancer"],
    icon: Bot,
    overviewPath: "/for-freelancers",
    appPath: "/freelancer/ai-agent",
    access: "auth+role",
    requiredRole: "freelancer",
    status: "beta",
    related: ["freelancer-workspace", "dalel-ai-guide"],
  },
  {
    id: "earnings-payouts",
    name: "Earnings & payouts",
    nameAr: "الأرباح والمدفوعات",
    description: "Track earnings, invoices and payouts in one finance view.",
    descriptionAr: "تابع الأرباح والفواتير والمدفوعات في عرض مالي واحد.",
    category: "sell",
    audience: ["freelancer"],
    icon: Wallet,
    overviewPath: "/for-freelancers",
    appPath: "/freelancer/earnings",
    access: "auth+role",
    requiredRole: "freelancer",
    status: "live",
    related: ["freelancer-workspace", "escrow-funding"],
  },

  // ── For organizations ──────────────────────────────────────────────────────
  {
    id: "business-workspace",
    name: "Business workspace",
    nameAr: "مساحة عمل الشركات",
    description:
      "Source talent and teams, route requests, approve work and track spend under one standard.",
    descriptionAr:
      "استقطب الكفاءات والفِرق، ووجّه الطلبات، واعتمد العمل، وتابع الإنفاق وفق معيار واحد.",
    category: "organization",
    audience: ["business"],
    icon: Building2,
    overviewPath: "/for-business",
    appPath: "/business",
    access: "auth+org",
    status: "live",
    related: ["vendors-procurement", "spend-analytics", "enterprise-workforce"],
  },
  {
    id: "vendors-procurement",
    name: "Vendors & procurement",
    nameAr: "المورّدون والمشتريات",
    description: "Manage vendors, requests and procurement with approvals.",
    descriptionAr: "أدِر المورّدين والطلبات والمشتريات مع الاعتمادات.",
    category: "organization",
    audience: ["business", "enterprise"],
    icon: Handshake,
    overviewPath: "/for-business",
    appPath: "/business/procurement",
    access: "auth+org",
    status: "live",
    related: ["business-workspace", "spend-analytics"],
  },
  {
    id: "spend-analytics",
    name: "Spend analytics",
    nameAr: "تحليلات الإنفاق",
    description: "See where spend is concentrated across projects, vendors and teams.",
    descriptionAr: "اعرف أين يتركّز الإنفاق عبر المشاريع والمورّدين والفِرق.",
    category: "organization",
    audience: ["business", "enterprise"],
    icon: LineChart,
    overviewPath: "/for-business",
    appPath: "/business/analytics",
    access: "auth+org",
    status: "live",
    related: ["business-workspace", "vendors-procurement"],
  },
  {
    id: "enterprise-workforce",
    name: "Enterprise workforce",
    nameAr: "القوى العاملة للمؤسسات",
    description:
      "Blended workforce, private talent pools, compliance, SSO/SCIM and spend governance.",
    descriptionAr:
      "قوى عاملة مدمجة، ومجمّعات كفاءات خاصة، وامتثال، وSSO/SCIM، وحوكمة إنفاق.",
    category: "organization",
    audience: ["enterprise"],
    icon: Landmark,
    overviewPath: "/enterprise",
    appPath: "/enterprise",
    access: "auth+org",
    status: "beta",
    related: ["business-workspace", "vendors-procurement"],
    note: "Enterprise controls (SSO, SCIM, compliance) vary in depth; confirm readiness per account.",
  },

  // ── Money & trust ──────────────────────────────────────────────────────────
  {
    id: "escrow-funding",
    name: "Escrow funding",
    nameAr: "التمويل عبر الضمان",
    description: "Money is held before work starts and released only against accepted work.",
    descriptionAr: "تُحتجز الأموال قبل بدء العمل ولا تُصرف إلا مقابل عمل مقبول.",
    category: "trust",
    audience: ["everyone"],
    icon: Wallet,
    overviewPath: "/trust",
    appPath: "/finance",
    access: "auth",
    status: "live",
    related: ["contracts", "verification", "disputes"],
  },
  {
    id: "verification",
    name: "Verification",
    nameAr: "التوثيق",
    description: "Identity, business and enterprise verification tiers you can see before you commit.",
    descriptionAr: "مستويات توثيق للهوية والأعمال والمؤسسات تراها قبل أن تلتزم.",
    category: "trust",
    audience: ["everyone"],
    icon: BadgeCheck,
    overviewPath: "/trust",
    appPath: "/verification",
    access: "auth",
    status: "live",
    related: ["escrow-funding", "trust-center"],
  },
  {
    id: "trust-center",
    name: "Trust & safety",
    nameAr: "الثقة والأمان",
    description: "How verification, escrow and dispute resolution protect every engagement.",
    descriptionAr: "كيف يحمي التوثيق والضمان وتسوية النزاعات كل تعاقد.",
    category: "trust",
    audience: ["everyone"],
    icon: ShieldCheck,
    overviewPath: "/trust",
    appPath: "/trust-center",
    access: "public",
    status: "live",
    related: ["verification", "escrow-funding", "disputes"],
  },
  {
    id: "disputes",
    name: "Disputes",
    nameAr: "النزاعات",
    description: "Raise and resolve disputes with a clear, evidence-based process.",
    descriptionAr: "ارفع النزاعات وحُلّها عبر عملية واضحة قائمة على الأدلة.",
    category: "trust",
    audience: ["client", "freelancer", "business"],
    icon: ShieldCheck,
    overviewPath: "/trust",
    appPath: "/client/disputes",
    access: "auth",
    status: "beta",
    related: ["trust-center", "contracts"],
  },
];

/** Lookup a feature by its stable id. */
export function getFeature(id: string): FeatureEntry | undefined {
  return FEATURES.find((f) => f.id === id);
}

/** Features in a given goal category. */
export function featuresByCategory(category: FeatureCategoryId): FeatureEntry[] {
  return FEATURES.filter((f) => f.category === category);
}

/**
 * Build a login URL that returns to a destination after sign-in.
 * Used for features that require authentication so the Master Ecosystem (and in-app CTAs)
 * can deep-link straight to the gated destination without the user losing their place.
 */
export function appLinkFor(feature: FeatureEntry): string {
  if (feature.access === "public") return feature.appPath;
  return `/login?redirect=${encodeURIComponent(feature.appPath)}`;
}
