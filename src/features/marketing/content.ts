import {
  Boxes,
  Brain,
  Building2,
  CalendarCheck,
  ClipboardCheck,
  Compass,
  CreditCard,
  FileSearch,
  Gauge,
  GraduationCap,
  Handshake,
  LineChart,
  Layers,
  Rocket,
  Search,
  ShieldCheck,
  Sparkles,
  Store,
  Target,
  Users,
  Wallet,
  Workflow,
} from "lucide-react";

import type { PublicPath } from "@/navigation/nav-config";

export interface MegaLink {
  label: string;
  description: string;
  to: PublicPath;
  icon: typeof Sparkles;
}

export interface MegaMenu {
  id: string;
  label: string;
  columns: { heading: string; links: MegaLink[] }[];
  feature?: { title: string; body: string; to: PublicPath; cta: string };
}

export const megaMenus: MegaMenu[] = [
  {
    id: "explore",
    label: "Explore",
    columns: [
      {
        heading: "Ways to solve a problem",
        links: [
          {
            label: "Search everything",
            description: "One search across every way of working",
            to: "/search",
            icon: Search,
          },
          {
            label: "Talent",
            description: "Freelancers, specialists and experts",
            to: "/talent",
            icon: Users,
          },
          {
            label: "Services",
            description: "Packaged, scoped and priced",
            to: "/services",
            icon: Store,
          },
          {
            label: "Solutions",
            description: "Outcome-based delivery programs",
            to: "/solutions",
            icon: Target,
          },
        ],
      },
      {
        heading: "Bigger capacity",
        links: [
          {
            label: "Teams",
            description: "Assembled squads with real capacity",
            to: "/teams",
            icon: Boxes,
          },
          {
            label: "Experts",
            description: "Senior advisory and diagnosis",
            to: "/experts",
            icon: GraduationCap,
          },
          {
            label: "Consultation",
            description: "Book a 45-minute diagnosis",
            to: "/consultation",
            icon: CalendarCheck,
          },
        ],
      },
    ],
    feature: {
      title: "Not sure what you need?",
      body: "Describe the problem in plain language. AI discovery routes it to the right way to solve it.",
      to: "/explore",
      cta: "Start AI discovery",
    },
  },
  {
    id: "business",
    label: "For Business",
    columns: [
      {
        heading: "Engage",
        links: [
          {
            label: "Hire talent",
            description: "Vetted individuals, matched and explained",
            to: "/talent",
            icon: Users,
          },
          {
            label: "Build a team",
            description: "Compose a squad around one outcome",
            to: "/teams",
            icon: Boxes,
          },
        ],
      },
      {
        heading: "Scale",
        links: [
          {
            label: "Managed projects",
            description: "We own scope, delivery and QA",
            to: "/solutions",
            icon: Workflow,
          },
          {
            label: "Private talent pool",
            description: "Your own bench, always warm",
            to: "/for-business",
            icon: Layers,
          },
          {
            label: "Enterprise",
            description: "Workforce, vendors, procurement, analytics",
            to: "/enterprise",
            icon: Building2,
          },
        ],
      },
    ],
  },
  {
    id: "freelancers",
    label: "For Freelancers",
    columns: [
      {
        heading: "Work",
        links: [
          {
            label: "Find work",
            description: "Problem-matched, not keyword-matched",
            to: "/for-freelancers",
            icon: Search,
          },
          {
            label: "Build services",
            description: "Package what you already do best",
            to: "/services",
            icon: Store,
          },
        ],
      },
      {
        heading: "Run & grow",
        links: [
          {
            label: "Freelancer OS",
            description: "Contracts, milestones, payments, proof",
            to: "/for-freelancers",
            icon: Gauge,
          },
          {
            label: "Growth",
            description: "Reputation built on verified outcomes",
            to: "/case-studies",
            icon: LineChart,
          },
        ],
      },
    ],
  },
];

export const primaryNav: { label: string; to: PublicPath }[] = [
  { label: "Search", to: "/search" },
  { label: "Saved", to: "/saved" },
  { label: "How It Works", to: "/how-it-works" },
  { label: "Pricing", to: "/pricing" },
  { label: "Trust", to: "/trust" },
];

export const solveWays = [
  {
    id: "expert",
    title: "Hire an expert",
    body: "One accountable specialist, matched to the shape of your problem.",
    icon: Users,
    to: "/talent" as PublicPath,
  },
  {
    id: "service",
    title: "Buy a service",
    body: "A fixed, scoped, pre-priced package that ships on a known date.",
    icon: Store,
    to: "/services" as PublicPath,
  },
  {
    id: "team",
    title: "Build a team",
    body: "Compose a squad with the exact roles the outcome demands.",
    icon: Boxes,
    to: "/teams" as PublicPath,
  },
  {
    id: "consultation",
    title: "Book a consultation",
    body: "45 minutes of senior diagnosis before you commit a budget.",
    icon: CalendarCheck,
    to: "/consultation" as PublicPath,
  },
  {
    id: "managed",
    title: "Let us manage it",
    body: "A managed outcome: we own scope, delivery, QA and verification.",
    icon: Workflow,
    to: "/solutions" as PublicPath,
  },
];

export const discoverySteps = [
  {
    id: "problem",
    label: "Problem",
    body: "“I need to launch an ecommerce store.”",
  },
  {
    id: "understanding",
    label: "Understanding",
    body: "Catalogue size, payments, logistics, launch date and budget band inferred.",
  },
  {
    id: "solution",
    label: "Solution",
    body: "E-commerce Launch solution: storefront, payments, ops handover.",
  },
  { id: "team", label: "Team", body: "Shopify engineer, CRO designer, ops lead, QA reviewer." },
  { id: "execution", label: "Execution", body: "Four funded milestones over six weeks." },
  { id: "outcome", label: "Outcome", body: "Store live, first 50 orders processed, proof filed." },
];

export const journeySteps = [
  { label: "Describe the problem", body: "Plain language. No job post, no spec required." },
  { label: "AI discovery", body: "Clarifying questions until the goal is unambiguous." },
  { label: "Scope & price", body: "Deliverables, milestones and a price band you approve." },
  { label: "Provider or team", body: "Matched providers with explained reasoning." },
  { label: "Contract & funding", body: "Milestones funded into escrow before work starts." },
  { label: "Execution & QA", body: "AI monitoring flags slippage before it costs you." },
  { label: "Verified outcome", body: "Acceptance, proof of work and reputation." },
];

export const freelancerBenefits = [
  { title: "Find work", body: "Matched on the problem you can solve, not keyword luck.", icon: Search },
  { title: "Build services", body: "Package your expertise into repeatable, priced offers.", icon: Store },
  { title: "Run your business", body: "Contracts, milestones, QA and documents in one place.", icon: Gauge },
  { title: "Get paid", body: "Escrow-funded milestones released on acceptance.", icon: Wallet },
  { title: "Grow", body: "Reputation compounds from verified outcomes, not star counts.", icon: LineChart },
];

export const businessFlow = [
  { title: "Problem", body: "Bring a goal, a blocker or a number you need to move." },
  { title: "AI", body: "Discovery turns it into scope, price and a delivery shape." },
  { title: "Talent", body: "Individuals, squads, agencies or vendors — matched and explained." },
  { title: "Project", body: "Funded milestones, live monitoring, structured QA." },
  { title: "Outcome", body: "Verified acceptance with evidence you can show the board." },
];

export const enterprisePillars = [
  { title: "Workforce", body: "Blended internal and external capacity in one view.", icon: Users },
  { title: "Talent pools", body: "Private, pre-approved benches per business unit.", icon: Layers },
  { title: "Vendors", body: "Agencies and companies under one delivery standard.", icon: Building2 },
  { title: "Procurement", body: "Approval chains, budgets and policy enforced in flow.", icon: ClipboardCheck },
  { title: "Analytics", body: "Spend, cycle time and outcome verification rates.", icon: LineChart },
  { title: "Integrations", body: "Ready for SSO, HRIS, finance and ticketing systems.", icon: Workflow },
];

export const trustPillars = [
  { title: "Verification", body: "Identity, business and enterprise verification tiers.", icon: ShieldCheck },
  { title: "Payment protection", body: "Milestones funded before work begins.", icon: CreditCard },
  { title: "Proof of work", body: "Evidence attached to every accepted outcome.", icon: FileSearch },
  { title: "Reviews", body: "Weighted by verified delivery, not volume.", icon: Handshake },
  { title: "QA", body: "Structured review gates before client acceptance.", icon: ClipboardCheck },
  { title: "Security", body: "Role-based access, session control and audit trails.", icon: ShieldCheck },
];

export const testimonials = [
  {
    quote:
      "We stopped writing briefs. We describe the blocker, approve the scope, and the delivery shape is already right.",
    name: "Dina Farouk",
    role: "Head of Growth, Marisa",
  },
  {
    quote:
      "The proof of work file is what changed it for us. Finance signs off because the outcome is evidenced.",
    name: "Tarek Nabil",
    role: "COO, Northline Logistics",
  },
  {
    quote:
      "As a freelancer I get matched to problems I actually solve. Fewer proposals, better contracts.",
    name: "Sara Adel",
    role: "Independent data engineer",
  },
];

export const caseStudies = [
  {
    slug: "marisa-ecommerce-launch",
    title: "Example: a wholesale brand launches a direct-to-consumer store",
    sector: "Retail",
    problem: "A wholesale brand needed direct-to-consumer revenue before the season ended.",
    work: "E-commerce Launch solution with a four-person squad and funded milestones.",
    evidence: "Storefront, payment reconciliation report, ops runbook handover.",
    result: "Example only. A real case study shows the delivered result and the evidence behind it.",
    metric: "Example, no figures",
  },
  {
    slug: "northline-support-automation",
    title: "Example: a logistics team shortens first-response time",
    sector: "Logistics",
    problem: "Support was drowning in repetitive shipment status requests.",
    work: "AI customer support solution, integrated with the existing ticket desk.",
    evidence: "Deflection dashboard, QA transcripts, rollback plan.",
    result: "Example only. A real case study shows the measured change and how it was verified.",
    metric: "Example, no figures",
  },
  {
    slug: "kestrel-activation-diagnosis",
    title: "Example: a SaaS team finds the real activation blocker",
    sector: "SaaS",
    problem: "Signups were healthy but week-one value was never reached.",
    work: "Consultation and diagnosis, then a targeted onboarding rebuild.",
    evidence: "Funnel analysis, experiment log, verified cohort lift.",
    result: "Example only. A real case study shows the verified cohort result.",
    metric: "Example, no figures",
  },
];

export const blogPosts = [
  {
    slug: "problem-first-hiring",
    title: "Problem-first hiring beats job-post hiring",
    excerpt:
      "Job posts encode a guess about the solution. Starting from the problem keeps every delivery option open.",
    category: "Perspective",
    readingTime: "6 min read",
    date: "2026-08-18",
    body: [
      "A job post is a solution in disguise. By the time you write “Senior Shopify developer, 3 months”, you have already decided the shape of the answer — often before anyone has checked whether the store is the constraint at all.",
      "Problem-first intake inverts that. You describe the outcome you need and the constraint you are living with. Discovery then produces the scope, the price band and the delivery shape together, so the choice between an expert, a service, a squad or a managed outcome is made with evidence rather than habit.",
      "The practical effect is fewer restarts. When scope is derived from the problem, the acceptance criteria are written before the contract is signed, and the argument at the end of the engagement simply does not happen.",
    ],
  },
  {
    slug: "what-verified-outcomes-mean",
    title: "What we mean by a verified outcome",
    excerpt:
      "Acceptance is not a thumbs up. It is evidence, attached to a milestone, checked against criteria written up front.",
    category: "Product",
    readingTime: "5 min read",
    date: "2026-07-02",
    body: [
      "Every accepted milestone carries a proof-of-work record: what was promised, what shipped, what evidence supports it and who reviewed it. That record is portable — it follows the provider's reputation and stays available to the client.",
      "Verification is deliberately boring. Criteria are agreed at scoping, QA checks them before client review, and the client accepts against the same list. No new requirements appear at acceptance.",
    ],
  },
  {
    slug: "pricing-work-you-cannot-specify",
    title: "How to price work you cannot fully specify yet",
    excerpt: "Price bands, funded milestones and a diagnosis step keep uncertainty from becoming risk.",
    category: "Playbook",
    readingTime: "7 min read",
    date: "2026-05-29",
    body: [
      "Uncertain work is not unpriceable work. It is work whose first milestone should be a diagnosis, with a narrow price and a clear decision point at the end.",
      "After the diagnosis, the remaining milestones can be priced tightly because the unknowns have been converted into findings. Funding milestone by milestone keeps both sides honest without freezing the whole budget on day one.",
    ],
  },
];

export const categories = [
  { name: "Engineering & Product", count: 412, icon: Rocket },
  { name: "Data & AI", count: 268, icon: Brain },
  { name: "Design & Brand", count: 331, icon: Sparkles },
  { name: "Growth & Marketing", count: 297, icon: LineChart },
  { name: "Commerce & Retail", count: 184, icon: Store },
  { name: "Operations & Automation", count: 156, icon: Workflow },
  { name: "Finance & Compliance", count: 121, icon: Wallet },
  { name: "Strategy & Advisory", count: 98, icon: Compass },
];

// Every line below has a source in docs/faq-sources.md. No plan price and no per-plan fee
// percentage exists in the backend (FeeSchedule holds one platform fee; no plan table), so none is shown.
export const pricingPlans = [
  {
    name: "Individual",
    price: "Free",
    period: "to browse and scope",
    body: "For people solving one problem at a time.",
    features: [
      "AI discovery and scoping",
      "Escrow-funded milestones",
      "Platform fee and taxes shown on the quote before you fund",
    ],
    cta: "Describe your problem",
    highlighted: false,
  },
  {
    name: "Business",
    price: "On request",
    period: "ask us for terms",
    body: "For teams running several engagements at once.",
    features: [
      "Everything in Individual",
      "Private talent pool and saved squads",
      "Approval chains for spend",
    ],
    cta: "Talk to us",
    highlighted: true,
  },
  {
    name: "Enterprise",
    price: "On request",
    period: "negotiated",
    body: "For workforce, vendor and procurement scale.",
    features: [
      "Everything in Business",
      "Procurement workflows",
      "Negotiated commercial terms",
    ],
    cta: "Talk to us",
    highlighted: false,
  },
];

export const helpTopics = [
  {
    title: "Getting started",
    items: [
      "How AI discovery turns a problem into scope",
      "Choosing between talent, service, team or managed outcome",
      "What happens before you spend anything",
    ],
  },
  {
    title: "Contracts & payments",
    items: [
      "How milestone funding and escrow work",
      "Changing scope mid-engagement",
      "Refunds, disputes and resolution",
    ],
  },
  {
    title: "Delivery & acceptance",
    items: [
      "What QA checks before client review",
      "Accepting a milestone and filing proof of work",
      "Rehiring and moving to a retainer",
    ],
  },
  {
    title: "Account & security",
    items: [
      "Verification tiers explained",
      "Sessions, devices and two-factor authentication",
      "Deleting your account and exporting data",
    ],
  },
];

export const statusServices = [
  { name: "Web application", state: "operational" as const },
  { name: "AI discovery", state: "operational" as const },
  { name: "Payments & escrow", state: "operational" as const },
  { name: "Notifications", state: "degraded" as const },
  { name: "Documents & storage", state: "operational" as const },
  { name: "Reporting & analytics", state: "operational" as const },
];

export const legalDocuments = {
  terms: {
    title: "Terms of service",
    updated: "2026-06-01",
    intro:
      "These terms describe how clients and providers use the platform, what each party is responsible for, and how engagements are formed and ended.",
    sections: [
      {
        heading: "Using the platform",
        body: "Accounts are personal, must contain accurate information, and may not be shared. Providers are independent and are not employees of the platform.",
      },
      {
        heading: "Engagements and contracts",
        body: "Every engagement is governed by the scope, milestones and acceptance criteria agreed inside the platform. Work performed outside a funded milestone is not covered.",
      },
      {
        heading: "Fees",
        body: "Platform fees are shown before a contract is signed and are charged on completed, accepted work.",
      },
      {
        heading: "Ending an engagement",
        body: "Either party may end an engagement between milestones. Funded, delivered work is settled through the resolution process.",
      },
    ],
  },
  privacy: {
    title: "Privacy notice",
    updated: "2026-06-01",
    intro:
      "This notice explains what information the platform collects, why it is collected, and the choices available to you.",
    sections: [
      {
        heading: "What we collect",
        body: "Account details, engagement content you submit, delivery records, and usage information needed to operate the service.",
      },
      {
        heading: "Why we collect it",
        body: "To match problems to providers, operate contracts and payments, maintain proof of work, and keep the platform safe.",
      },
      {
        heading: "Your choices",
        body: "You can export your data, correct your details, and delete your account from the security centre.",
      },
    ],
  },
  cookies: {
    title: "Cookie notice",
    updated: "2026-06-01",
    intro: "Cookies keep you signed in, remember your language and theme, and help us measure reliability.",
    sections: [
      {
        heading: "Essential",
        body: "Session, security and preference cookies. These cannot be switched off without breaking the service.",
      },
      {
        heading: "Analytics",
        body: "Aggregated usage measurement used to find broken flows and slow pages.",
      },
      { heading: "Control", body: "You can clear or block cookies in your browser at any time." },
    ],
  },
  community: {
    title: "Community standards",
    updated: "2026-06-01",
    intro: "The standards that keep problem-first work honest for both sides of an engagement.",
    sections: [
      {
        heading: "Be accurate",
        body: "Profiles, portfolios and proof of work must describe work you actually did.",
      },
      {
        heading: "Stay in scope",
        body: "Changes belong in a scope change, not in pressure applied at acceptance.",
      },
      {
        heading: "Respect people",
        body: "Harassment, discrimination and abusive conduct end an account.",
      },
    ],
  },
  payments: {
    title: "Payments policy",
    updated: "2026-06-01",
    intro: "How money moves: funding, holding, releasing and disputing.",
    sections: [
      {
        heading: "Funding",
        body: "Milestones are funded before execution begins. Funds are held, not paid, until acceptance.",
      },
      {
        heading: "Release",
        body: "Acceptance releases the milestone. Automatic release applies after the review window if no response is given.",
      },
      {
        heading: "Disputes",
        body: "Disputed milestones enter resolution, where evidence and acceptance criteria decide the outcome.",
      },
    ],
  },

  // ── Added for the Legal & Privacy Center (specs 10 + 10B) ──────────────────
  // These are product-copy defaults, NOT final legal text. Every document that depends on the
  // real company entity, providers, hosting regions or jurisdiction obligations carries
  // `requiresLegalReview: true` so the UI shows a clear "requires legal review" banner.

  "acceptable-use": {
    title: "Acceptable use policy",
    updated: "2026-06-01",
    requiresLegalReview: true,
    intro: "What is and isn't allowed on USAM, for everyone's safety and trust.",
    sections: [
      {
        heading: "Honest use",
        body: "No fraud, misrepresentation of identity or skills, fake reviews, or manipulation of matching, pricing or reputation.",
      },
      {
        heading: "Prohibited content and conduct",
        body: "No illegal content, harassment, discrimination, malware, or attempts to breach security or access data you are not authorized to see.",
      },
      {
        heading: "Off-platform circumvention",
        body: "Where the platform's model relies on on-platform engagements, circumventing fees or protections may be restricted. Specific rules require review and configuration.",
      },
      {
        heading: "Enforcement",
        body: "Violations can lead to content removal, feature restriction, or account suspension or termination under the Terms of Service.",
      },
    ],
  },

  "ai-data-use": {
    title: "AI & data use notice",
    updated: "2026-06-01",
    intro:
      "How USAM uses AI (including Dalel) to help you, what data is involved, and the limits that keep AI outputs honest.",
    sections: [
      {
        heading: "What AI does here",
        body: "AI helps understand your request, structure a brief, and recommend relevant options. Marketplace facts such as availability, verification, transaction status and final pricing are checked against USAM systems, not taken from AI-generated text.",
      },
      {
        heading: "Your data and AI",
        body: "AI features operate on the data needed for the task and respect your access permissions. Only share information needed for the task; do not paste passwords, payment credentials or highly sensitive data unless a feature specifically asks and explains why.",
      },
      {
        heading: "External AI providers",
        body: "USAM may use an external AI provider to process some requests. The specific provider(s), data location and training/use terms depend on configuration and are listed once verified.",
      },
      {
        heading: "Human decisions and review",
        body: "AI does not autonomously sign contracts, release money, or make legally significant account decisions. Material AI-assisted matching decisions can be explained and reviewed where configured.",
      },
    ],
  },

  "payments-refunds": {
    title: "Payment, refund & cancellation terms",
    updated: "2026-06-01",
    requiresLegalReview: true,
    intro:
      "How payments, fees, refunds and cancellations work. Exact financial outcomes are policy-driven and versioned.",
    sections: [
      {
        heading: "Payments and fees",
        body: "Fees and the price breakdown (subtotal, platform/service fee, taxes where applicable, credits and total) are shown before you confirm a payment. There are no hidden mandatory fees.",
      },
      {
        heading: "Currency",
        body: "The platform's base accounting currency is the Egyptian Pound (EGP). Where a payment is taken in another currency or converted, the amounts, rate reference and any conversion fees are disclosed before you confirm.",
      },
      {
        heading: "Refunds",
        body: "Refund eligibility depends on the engagement type (service, project, milestone, consultation, solution, managed outcome, retainer, subscription or custom project) and its state. Possible outcomes include full refund, partial refund, credit, or no refund. The applicable rule and policy version are recorded with the transaction.",
      },
      {
        heading: "Cancellations",
        body: "Cancellation outcomes depend on whether work has started, whether a milestone was submitted or accepted, and the engagement type. Retainers and subscriptions follow their own cancellation terms.",
      },
      {
        heading: "Payment protection and held funds",
        body: "Where USAM holds funds pending delivery or acceptance, those funds are reserved and released against accepted work. The exact legal structure and terminology require review and configuration.",
      },
    ],
  },

  "payment-security": {
    title: "Payment & card security",
    titleAr: "أمان الدفع والبطاقات",
    updated: "2026-06-01",
    version: "2026.06.01",
    effective: "2026-06-01",
    requiresLegalReview: true,
    // The company name / site URL are configuration placeholders — REQUIRES CONFIGURATION.
    // They must be set from the real legal entity before publication (do not ship brackets).
    intro:
      "USAM ([Your site / company name]) is committed to protecting the privacy and security of your financial and personal information. This policy explains how we collect, use, and protect your payment data when you carry out transactions on our site ([your site URL]).",
    introAr:
      "تلتزم [اسم موقعك / اسم شركتك] بحماية خصوصية وأمان معلوماتك المالية والشخصية. توضح هذه السياسة كيف نقوم بجمع واستخدام وحماية بيانات الدفع الخاصة بك عند إجراء المعاملات على موقعنا [رابط موقعك].",
    sections: [
      {
        heading: "How card payments are processed",
        body: "Card payments are intended to be processed through an approved payment provider using the provider's secure payment components. The frontend success screen is never the source of truth; a payment is confirmed only after the provider and a verified webhook confirm it.",
      },
      {
        heading: "Card data handling",
        body: "USAM does not aim to store raw card numbers, CVV/CVC, PINs or authentication secrets in its ordinary databases. Where supported, the platform stores only provider tokens or references and limited metadata such as card brand and last four digits.",
      },
      {
        heading: "Payouts",
        body: "Payout destination details are masked after entry, and changes to a payout destination are protected with authentication and audit.",
      },
      {
        heading: "What we do not claim",
        body: "No system is '100% secure'. USAM applies technical and organizational safeguards designed to protect payment information. Specific controls and the payment provider(s) are listed once verified. Final PCI DSS and provider requirements must be confirmed before production.",
      },
    ],
  },

  "data-rights": {
    title: "Your data rights",
    updated: "2026-06-01",
    requiresLegalReview: true,
    intro:
      "The privacy rights available to you and how to exercise them. The exact rights and response deadlines depend on your applicable jurisdiction.",
    sections: [
      {
        heading: "Available requests",
        body: "Depending on your jurisdiction you may request access to your data, correction, deletion, restriction, objection, consent withdrawal, a data export, a marketing opt-out, or review of an AI-assisted decision.",
      },
      {
        heading: "How to make a request",
        body: "Signed-in users can start a request from the Privacy Center (Settings → Privacy & Data). You may be asked to verify your identity before a request is fulfilled.",
      },
      {
        heading: "Response times",
        body: "Response deadlines depend on the request type and applicable jurisdiction and are not a single global number. We will tell you the applicable timeframe when you submit a request.",
      },
      {
        heading: "Retained records",
        body: "Some information may be retained for legal, financial, security, contractual or dispute reasons even after an account is deleted, and is kept access-restricted according to its purpose.",
      },
    ],
  },

  security: {
    title: "Security",
    updated: "2026-06-01",
    requiresLegalReview: true,
    intro: "The safeguards USAM uses to protect the platform and your data.",
    sections: [
      {
        heading: "Our approach",
        body: "USAM uses technical and organizational safeguards designed to protect platform and user data, including authenticated sessions, access controls and audit trails.",
      },
      {
        heading: "Payments and sensitive data",
        body: "Payment and verification data are handled under stricter access controls, and sensitive fields are excluded from analytics and error reporting.",
      },
      {
        heading: "Reporting a concern",
        body: "If you believe you have found a security issue, contact support. The dedicated security contact and disclosure process are published once configured.",
      },
      {
        heading: "What we do not claim",
        body: "We do not claim to be '100% secure', 'impossible to hack' or 'fully compliant with every law'. We publish only controls that actually exist.",
      },
    ],
  },

  "provider-terms": {
    title: "Provider & freelancer terms",
    updated: "2026-06-01",
    requiresLegalReview: true,
    intro: "Additional terms for freelancers, specialists, experts, consultants, teams and agencies.",
    sections: [
      {
        heading: "Accuracy",
        body: "Your profile, listings, qualifications and proof of work must describe work you actually did and claims you can support.",
      },
      {
        heading: "Delivery and confidentiality",
        body: "Deliver the agreed scope, respect client confidentiality, and handle any client data you receive responsibly.",
      },
      {
        heading: "Fees, payouts and tax",
        body: "Platform fees/commission and payout requirements apply as disclosed. You are responsible for your own tax obligations.",
      },
      {
        heading: "Reputation integrity",
        body: "Do not manipulate reviews, matching or reputation. Disclosure rules for AI-assisted work and subcontracting apply where adopted.",
      },
    ],
  },

  "business-terms": {
    title: "Business & enterprise terms",
    updated: "2026-06-01",
    requiresLegalReview: true,
    intro: "Additional terms for businesses, companies and enterprise organizations.",
    sections: [
      {
        heading: "Organization responsibility",
        body: "Organization administrators are responsible for their authorized users and for the instructions they give to the platform.",
      },
      {
        heading: "Candidate and provider data",
        body: "Use candidate and provider data only for legitimate hiring/engagement purposes and in line with the Privacy Notice and applicable law.",
      },
      {
        heading: "Procurement and vendors",
        body: "Procurement, vendor management and approvals follow your organization's configured workflow and these terms.",
      },
      {
        heading: "Enterprise controls",
        body: "Enterprise features such as SSO, SCIM, integrations and retention configuration may require a separate data-processing agreement.",
      },
    ],
  },

  "candidate-privacy": {
    title: "Candidate & job-seeker privacy notice",
    updated: "2026-06-01",
    requiresLegalReview: true,
    intro:
      "How your information is used when you apply to an opportunity or are considered for work.",
    sections: [
      {
        heading: "What is collected and why",
        body: "Your application information is used to process the application and may be shared with the organization responsible for the opportunity. Matching or screening tools may assist where enabled.",
      },
      {
        heading: "Recipients",
        body: "Where an employer or organization becomes an independent controller for your data, that is reflected in our architecture and contracts.",
      },
      {
        heading: "AI-assisted processing",
        body: "Some matching or screening may be AI-assisted. You can ask about and request review of material AI-assisted decisions where configured.",
      },
      {
        heading: "Retention and rights",
        body: "Retention periods and your rights depend on your jurisdiction and are described in Your Data Rights.",
      },
    ],
  },

  subprocessors: {
    title: "Subprocessors",
    updated: "2026-06-01",
    requiresLegalReview: true,
    intro:
      "The third-party service providers that may process personal data on USAM's behalf. The current list is published only after each provider is verified.",
    sections: [
      {
        heading: "How this list works",
        body: "Each entry shows the provider, its purpose, the processing category, and relevant processing regions once verified. We do not list a provider that USAM merely considered but does not use.",
      },
      {
        heading: "Current subprocessors",
        body: "The verified subprocessor list is generated from the platform's processor registry and is populated during launch configuration. Until then, this section intentionally lists none rather than guessing.",
      },
      {
        heading: "Changes",
        body: "Material changes to subprocessors are reflected here and, where required, communicated to affected customers.",
      },
    ],
  },

  "international-transfers": {
    title: "International data transfers",
    updated: "2026-06-01",
    requiresLegalReview: true,
    intro: "When personal data may be processed outside your country, and the safeguards involved.",
    sections: [
      {
        heading: "When transfers happen",
        body: "Some service providers may process personal data in countries different from your country of residence.",
      },
      {
        heading: "Safeguards",
        body: "USAM maintains a transfer register and applies jurisdiction-specific requirements and approved safeguards where required. Actual transfer locations and safeguards are listed only after they are verified.",
      },
      {
        heading: "Jurisdiction specifics",
        body: "Egypt and Saudi Arabia cross-border transfer requirements (including any licensing/permit or approved-mechanism obligations) are tracked and must be confirmed with counsel before production.",
      },
    ],
  },
};
