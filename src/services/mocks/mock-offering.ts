/**
 * Offering detail mocks. Derived from the discovery dataset so a card and its
 * detail page always agree, and shaped like the future REST detail endpoints.
 */
import { slugForItem } from "@/lib/slug";
import type { Money } from "@/types";
import type { DiscoveryItem } from "@/types/discovery";
import type {
  BookingConfirmation,
  BookingRequest,
  CaseStudy,
  ConsultationOutcome,
  ExpertProfile,
  ReviewEntry,
  ServiceOffering,
  SimilarRef,
  SolutionOffering,
  TalentProfile,
  TeamProfile,
} from "@/types/offering";

import { allDiscoveryItems } from "./mock-discovery";

const usd = (amount: number): Money => ({ amount: Math.round(amount), currency: "USD" });

function seed(value: string) {
  let h = 0;
  for (let i = 0; i < value.length; i += 1) h = (h * 31 + value.charCodeAt(i)) % 100000;
  return h;
}
const pick = <T,>(list: T[], n: number): T => list[n % list.length]!;

const byId = new Map(allDiscoveryItems.map((item) => [item.id, item]));
const bySlug = new Map(allDiscoveryItems.map((item) => [slugForItem(item), item]));

export function findOffering(kind: DiscoveryItem["kind"], key: string): DiscoveryItem | undefined {
  const found = bySlug.get(key) ?? byId.get(key);
  return found && found.kind === kind ? found : undefined;
}

function similarTo(item: DiscoveryItem, count = 3): SimilarRef[] {
  return allDiscoveryItems
    .filter((other) => other.kind === item.kind && other.id !== item.id)
    .sort((a, b) => Math.abs(a.matchScore - item.matchScore) - Math.abs(b.matchScore - item.matchScore))
    .slice(0, count)
    .map((other) => ({
      id: other.id,
      slug: slugForItem(other),
      kind: other.kind,
      title: other.title,
      subtitle: other.subtitle,
      rating: other.rating,
      price: other.price,
      priceSuffix: other.priceSuffix,
    }));
}

const reviewAuthors = [
  { author: "Dana Fouad", role: "Head of Product, Fintech" },
  { author: "Mark Ellison", role: "COO, Logistics" },
  { author: "Salma Reda", role: "Founder, D2C brand" },
  { author: "Peter Kaufmann", role: "VP Engineering, SaaS" },
  { author: "Aya Mostafa", role: "Growth lead, Marketplace" },
];

function reviewsFor(id: string, rating: number, count: number): ReviewEntry[] {
  const n = seed(id);
  return Array.from({ length: 4 }, (_, i) => {
    const person = pick(reviewAuthors, n + i);
    const value = Math.max(3.5, Math.min(5, rating + (i % 2 === 0 ? 0.2 : -0.3)));
    return {
      id: `${id}_review_${i + 1}`,
      author: person.author,
      role: person.role,
      rating: Number(value.toFixed(1)),
      at: `2026-0${(n + i) % 8 + 1}-1${i}`,
      body:
        i % 2 === 0
          ? "Started from our problem rather than a task list. Scope was written down before anyone touched the work, and every milestone was accepted against it."
          : "Communication was predictable and evidence-backed. When a dependency slipped we saw it the same week, with a re-plan instead of a surprise.",
      outcome: `Outcome verified · ${count} similar engagements on record`,
    };
  });
}

function caseStudiesFor(item: DiscoveryItem, count = 3): CaseStudy[] {
  const n = seed(item.id);
  return Array.from({ length: count }, (_, i) => {
    const industry = pick(item.facets.industries, n + i);
    const tech = item.facets.skills;
    return {
      id: `${item.id}_case_${i + 1}`,
      title: `${industry} · ${pick(["activation rebuild", "retention programme", "platform migration", "data trust reset"], n + i)}`,
      client: pick(["Confidential scale-up", "Series B marketplace", "Regional retailer", "Public sector agency"], n + i),
      industry,
      problem: pick(
        [
          "Signups grew but activation stalled below 20%.",
          "Support volume doubled while the team stayed flat.",
          "Reporting disagreed across finance, product and ops.",
          "Enterprise deals stalled on security review.",
        ],
        n + i,
      ),
      context: "Existing team of six, legacy stack, no analytics baseline and a board deadline eight weeks out.",
      role: pick(["Lead engineer and accountable owner", "Delivery lead", "Principal consultant", "Embedded specialist"], n + i),
      approach: [
        "Diagnosed the funnel with session data and 12 customer interviews.",
        "Rewrote the scope around one measurable outcome instead of a feature list.",
        "Shipped weekly behind flags with acceptance criteria agreed up front.",
      ],
      deliverables: [
        "Instrumented funnel and metric definitions",
        "Redesigned onboarding flow",
        "Runbook and handover session",
      ],
      technology: tech.slice(0, 4),
      result: pick(
        [
          "Activation moved from 18% to 31% in nine weeks.",
          "Manual handling dropped 62% and stayed down after handover.",
          "One agreed metrics layer replaced four spreadsheets.",
          "Security review passed on first submission.",
        ],
        n + i,
      ),
      metrics: [
        { label: "Primary metric", value: `${20 + ((n + i) % 40)}%`, delta: "+" },
        { label: "Time to result", value: `${6 + ((n + i) % 8)} weeks` },
        { label: "Budget variance", value: `${(n + i) % 5}%` },
      ],
      evidence: [
        { label: "Signed acceptance record", type: "document" },
        { label: "Before/after dashboard", type: "dashboard" },
        { label: "Client reference available", type: "reference" },
      ],
      verification: {
        status: i === 0 ? "verified" : i === 1 ? "client_confirmed" : "self_reported",
        verifiedBy: i === 0 ? "Platform verification team" : "Client",
        at: `2026-0${((n + i) % 8) + 1}-0${(i % 8) + 1}`,
      },
    };
  });
}

/* ------------------------------ talent ------------------------------ */

export function talentProfile(key: string): TalentProfile | undefined {
  const item = findOffering("talent", key);
  if (!item || !item.talent) return undefined;
  const n = seed(item.id);
  const rate = item.talent.hourlyRate?.amount ?? 80;
  const services = allDiscoveryItems
    .filter((s) => s.kind === "service")
    .slice(n % 4, (n % 4) + 3)
    .map((s) => ({
      id: s.id,
      slug: slugForItem(s),
      title: s.title,
      price: s.price ?? usd(1200),
      deliveryDays: s.facets.deliveryDays,
    }));

  return {
    id: item.id,
    slug: slugForItem(item),
    name: item.title,
    title: item.talent.headline,
    providerType: item.talent.providerType,
    verification: item.facets.verification,
    availability: item.facets.availability,
    location: item.facets.location,
    timezone: item.facets.timezone,
    languages: item.facets.languages,
    rating: item.rating,
    reviewCount: item.reviewCount,
    completedProjects: item.talent.completedProjects,
    responseTime: `${1 + (n % 6)}h median response`,
    successRate: 90 + (n % 10),
    repeatHireRate: 40 + (n % 45),
    about:
      "I work backwards from the outcome you need, not the tasks you listed. Most engagements start with a short diagnosis, then a written scope with acceptance criteria, then weekly delivery you can verify. I have spent " +
      `${item.facets.experienceYears} years in ${item.facets.industries.join(" and ")}, mostly with teams who already tried the obvious fix.`,
    skills: item.facets.skills,
    verifiedSkills: item.facets.skills.slice(0, 3).map((name, i) => ({
      name,
      level: 78 + ((n + i * 7) % 20),
      verifiedBy: i === 0 ? "Skill assessment" : "Client-verified delivery",
    })),
    caseStudies: caseStudiesFor(item),
    portfolio: Array.from({ length: 4 }, (_, i) => ({
      id: `${item.id}_pf_${i + 1}`,
      title: `${pick(item.facets.skills, n + i)} work sample`,
      category: pick(item.facets.industries, n + i),
      summary: "Annotated artefact with the decision behind it, not just a screenshot.",
    })),
    services,
    workHistory: Array.from({ length: 4 }, (_, i) => ({
      id: `${item.id}_wh_${i + 1}`,
      title: `${pick(["Activation programme", "Platform rebuild", "Analytics foundation", "Retention sprint"], n + i)}`,
      client: pick(["Confidential", "Series A SaaS", "Retail group", "Health platform"], n + i),
      period: `202${4 + (i % 2)} · ${3 + i} months`,
      engagement: pick(["Talent hire", "Service", "Managed outcome", "Retainer"], n + i),
      outcome: pick(["Outcome verified", "Accepted on first review", "Extended into retainer"], n + i),
      rating: Number(Math.min(5, item.rating + 0.1).toFixed(1)),
    })),
    outcomes: [
      { label: "Outcomes verified", value: `${8 + (n % 30)}` },
      { label: "On-time acceptance", value: `${88 + (n % 11)}%` },
      { label: "Repeat clients", value: `${40 + (n % 45)}%` },
      { label: "Avg. engagement", value: `${4 + (n % 8)} weeks` },
    ],
    reviews: reviewsFor(item.id, item.rating, item.reviewCount),
    availabilityDetail: {
      capacityPct: item.talent.capacityPct,
      hoursPerWeek: 10 + (n % 30),
      nextOpening: item.facets.availability === "available" ? "This week" : `In ${1 + (n % 4)} weeks`,
      workMode: item.facets.workMode,
    },
    rates: [
      { label: "Hourly", price: usd(rate), note: "Minimum 10 hours per week" },
      { label: "Weekly sprint", price: usd(rate * 32), note: "Four days, agreed acceptance criteria" },
      { label: "Monthly retainer", price: usd(rate * 110), note: "Reserved capacity, priority response" },
    ],
    similar: similarTo(item),
  };
}

/* ------------------------------ service ------------------------------ */

export function serviceOffering(key: string): ServiceOffering | undefined {
  const item = findOffering("service", key);
  if (!item || !item.service) return undefined;
  const n = seed(item.id);
  const base = item.service.packages[0]?.price.amount ?? 1500;
  const days = item.facets.deliveryDays;
  const provider = allDiscoveryItems.find((t) => t.kind === "talent" && t.title === item.providerName)
    ?? allDiscoveryItems.find((t) => t.kind === "talent")!;

  return {
    id: item.id,
    slug: slugForItem(item),
    title: item.title,
    category: item.service.category,
    summary: item.subtitle,
    description:
      "A productised engagement with a written scope, a fixed price and an acceptance test. You are buying a defined result and the evidence that it happened — not a block of hours.",
    gallery: Array.from({ length: 4 }, (_, i) => ({
      id: `${item.id}_g_${i + 1}`,
      caption: pick(["Deliverable preview", "Before / after", "Sample report", "Process map"], n + i),
      tone: pick(["brand", "muted", "accent", "surface"], n + i),
    })),
    provider: {
      id: provider.id,
      slug: slugForItem(provider),
      name: provider.title,
      title: provider.talent?.headline ?? "Independent specialist",
      rating: provider.rating,
      reviewCount: provider.reviewCount,
      verification: provider.facets.verification,
      responseTime: `${1 + (n % 5)}h median response`,
    },
    rating: item.rating,
    reviewCount: item.reviewCount,
    deliverables: [
      "Written scope with acceptance criteria",
      "Working deliverable in your environment",
      "Measurement plan for the agreed outcome",
      "Handover session and runbook",
    ],
    packages: [
      {
        id: "basic",
        name: "Basic",
        price: usd(base),
        deliveryDays: days,
        revisions: 1,
        summary: "The core deliverable, scoped tight.",
        deliverables: ["Discovery call", "Core deliverable", "One revision round"],
      },
      {
        id: "standard",
        name: "Standard",
        price: usd(base * 1.8),
        deliveryDays: days + 7,
        revisions: 3,
        summary: "Core deliverable plus implementation support.",
        deliverables: ["Everything in Basic", "Implementation support", "Measurement plan", "Three revision rounds"],
      },
      {
        id: "premium",
        name: "Premium",
        price: usd(base * 3),
        deliveryDays: days + 21,
        revisions: 5,
        summary: "Delivered, measured and verified end to end.",
        deliverables: [
          "Everything in Standard",
          "Outcome verification on acceptance",
          "30 days of post-delivery support",
          "Team enablement session",
        ],
      },
    ],
    addons: [
      { id: "rush", label: "Priority delivery", price: usd(base * 0.25), deliveryDays: -Math.ceil(days * 0.3), description: "Moves to the front of the queue." },
      { id: "workshop", label: "Team workshop", price: usd(900), deliveryDays: 2, description: "Half-day session with your team." },
      { id: "audit", label: "Follow-up audit", price: usd(1200), deliveryDays: 5, description: "Re-measure 30 days after delivery." },
      { id: "docs", label: "Extended documentation", price: usd(600), deliveryDays: 3, description: "Full written handover pack." },
    ],
    requirements: [
      "Access to the relevant accounts or repository",
      "One decision-maker available for weekly review",
      "Existing data or research, if any",
    ],
    process: [
      { label: "Scope", body: "We agree the outcome and the acceptance test in writing." },
      { label: "Kickoff", body: "Access, context and constraints in one session." },
      { label: "Delivery", body: "Weekly increments you can review as they land." },
      { label: "Acceptance", body: "Measured against the criteria, then funds release." },
    ],
    faq: [
      { question: "What if the scope changes?", answer: "Changes are priced as an addendum before work continues — never silently absorbed." },
      { question: "Who owns the output?", answer: "You do, on acceptance. Licences for third-party assets are listed in the handover." },
      { question: "What happens if the outcome is missed?", answer: "Acceptance is tied to the criteria. If they are not met, the remaining work is completed at no extra cost." },
    ],
    examples: Array.from({ length: 3 }, (_, i) => ({
      id: `${item.id}_ex_${i + 1}`,
      title: `${pick(item.facets.industries, n + i)} engagement`,
      result: pick(["Activation +31%", "Support load -62%", "Checkout +18%", "Review passed first time"], n + i),
    })),
    reviews: reviewsFor(item.id, item.rating, item.reviewCount),
    related: similarTo(item),
    customization: {
      unitLabel: pick(["screens", "pages", "integrations", "reports", "workflows"], n),
      unitPrice: usd(Math.max(180, Math.round(base * 0.12))),
      maxUnits: 12,
      rushSurchargePct: 25,
      extendedDiscountPct: 8,
    },
  };
}

/* ------------------------------ solution ------------------------------ */

export function solutionOffering(key: string): SolutionOffering | undefined {
  const item = findOffering("solution", key);
  if (!item || !item.solution) return undefined;
  const n = seed(item.id);
  const base = item.price?.amount ?? 20000;
  const weeks = item.solution.timelineWeeks;
  const team = allDiscoveryItems.filter((t) => t.kind === "team")[n % 6]!;

  return {
    id: item.id,
    slug: slugForItem(item),
    title: item.title,
    problem: item.solution.problem,
    desiredOutcome: item.solution.outcome,
    recommendation:
      "Run this as a managed outcome: one accountable delivery lead, a small cross-functional team and acceptance tied to the metric rather than to hours worked.",
    includedServices: allDiscoveryItems
      .filter((s) => s.kind === "service")
      .slice(n % 5, (n % 5) + 4)
      .map((s) => ({ id: s.id, slug: slugForItem(s), title: s.title, price: s.price ?? usd(1500) })),
    roles: item.solution.teamRoles.map((role, i) => ({
      role,
      count: i === 0 ? 1 : 1 + ((n + i) % 2),
      allocationPct: 40 + ((n + i * 13) % 60),
    })),
    team: { name: team.title, focus: team.subtitle, teamId: slugForItem(team) },
    timelineWeeks: weeks,
    milestones: [
      { id: "m1", label: "Diagnosis and baseline", weeks: 2, outcome: "Agreed baseline metric and written scope", deliverables: ["Baseline report", "Scope and acceptance criteria"] },
      { id: "m2", label: "Build the first slice", weeks: Math.max(2, Math.round(weeks * 0.35)), outcome: "First measurable change in production", deliverables: ["Working increment", "Instrumentation"] },
      { id: "m3", label: "Scale and harden", weeks: Math.max(2, Math.round(weeks * 0.35)), outcome: "Rolled out across the target segment", deliverables: ["Full rollout", "Runbook", "Team enablement"] },
      { id: "m4", label: "Verify and hand over", weeks: 2, outcome: item.solution.outcome, deliverables: ["Outcome verification pack", "Handover"] },
    ],
    pricing: {
      base: usd(base),
      band: { low: usd(base * 0.85), high: usd(base * 1.4) },
      model: "Milestone-funded. Each milestone is funded on acceptance of the previous one.",
    },
    assumptions: [
      "Your team can give one decision-maker two hours a week.",
      "Existing data is accessible within the first week.",
      "No change of platform mid-engagement.",
    ],
    dependencies: [
      "Environment and repository access by kickoff",
      "Legal and security review completed in parallel",
      "Third-party vendor cooperation where integrations are involved",
    ],
    acceptanceCriteria: [
      `${item.solution.outcome} measured against the agreed baseline`,
      "All deliverables handed over with documentation",
      "No open critical defects at handover",
    ],
    risks: [
      { label: "Data quality below assumption", severity: "medium", mitigation: "Week-one audit; scope re-priced before build if the baseline is unusable." },
      { label: "Stakeholder availability", severity: item.solution.risk, mitigation: "Named decision-maker and a fixed weekly review slot." },
      { label: "Dependency on third-party vendor", severity: "low", mitigation: "Parallel path agreed at kickoff." },
    ],
    expectedOutcome: [
      { label: "Target", value: item.solution.outcome },
      { label: "Time to result", value: `${weeks} weeks` },
      { label: "Verification", value: "Measured and signed on acceptance" },
    ],
    addons: [
      { id: "change", label: "Change management", price: usd(4500), deliveryDays: 14, description: "Enablement and rollout support for your team." },
      { id: "support", label: "90-day support", price: usd(6000), deliveryDays: 90, description: "Priority support after handover." },
      { id: "exec", label: "Executive reporting", price: usd(2400), deliveryDays: 7, description: "Board-ready reporting on the outcome metric." },
    ],
    related: similarTo(item),
  };
}

/* ------------------------------ team ------------------------------ */

const memberNames = ["Yousef Amin", "Sara Nabil", "Karim Fathy", "Lina Haddad", "Omar Shafik", "Nour El Sayed", "Hana Darwish", "Tarek Mansour"];

export function teamProfile(key: string): TeamProfile | undefined {
  const item = findOffering("team", key);
  if (!item || !item.team) return undefined;
  const n = seed(item.id);

  return {
    id: item.id,
    slug: slugForItem(item),
    name: item.title,
    focus: item.subtitle,
    about:
      "A standing squad that arrives complete: delivery lead, engineering, design and analysis already used to working together. You get one contract, one accountable lead and a capacity plan instead of five separate hires.",
    verification: item.facets.verification,
    rating: item.rating,
    reviewCount: item.reviewCount,
    members: item.team.members.map((member, i) => ({
      id: `${item.id}_m_${i + 1}`,
      name: pick(memberNames, n + i * 3),
      initials: member.initials,
      role: member.role,
      skills: item.facets.skills.slice(i % 2, (i % 2) + 3),
      years: 3 + ((n + i * 5) % 14),
    })),
    skills: item.facets.skills,
    industries: item.facets.industries,
    pastProjects: item.team.pastWork.concat(["Marketplace pricing rebuild"]).map((title, i) => ({
      id: `${item.id}_p_${i + 1}`,
      title,
      industry: pick(item.facets.industries, n + i),
      outcome: pick(["Outcome verified on acceptance", "Delivered two weeks early", "Extended into a retainer"], n + i),
      duration: `${2 + ((n + i) % 6)} months`,
    })),
    capacity: {
      availablePct: item.team.capacityPct,
      hoursPerWeek: 30 + (n % 80),
      nextOpening: item.facets.availability === "available" ? "This week" : `In ${1 + (n % 5)} weeks`,
    },
    availability: item.facets.availability,
    pricing: {
      monthly: item.price ?? usd(18000),
      sprint: usd((item.price?.amount ?? 18000) / 4),
      note: "Reserved capacity, billed monthly. Sprint pricing available for a fixed two-week scope.",
    },
    performance: [
      { label: "On-time delivery", value: `${88 + (n % 11)}%` },
      { label: "Outcome acceptance", value: `${90 + (n % 9)}%` },
      { label: "Avg. engagement", value: `${3 + (n % 7)} months` },
      { label: "Client retention", value: `${60 + (n % 35)}%` },
    ],
    reviews: reviewsFor(item.id, item.rating, item.reviewCount),
    related: similarTo(item),
  };
}

/* ------------------------------ expert ------------------------------ */

export function expertProfile(key: string): ExpertProfile | undefined {
  const item = findOffering("expert", key);
  if (!item || !item.expert) return undefined;
  const n = seed(item.id);
  const rate = item.expert.consultationRate.amount;
  const dates = ["Mon 14 Sep", "Tue 15 Sep", "Wed 16 Sep", "Thu 17 Sep", "Fri 18 Sep"];

  return {
    id: item.id,
    slug: slugForItem(item),
    name: item.title,
    title: item.expert.specialty,
    specialty: item.expert.specialty,
    verification: item.facets.verification,
    rating: item.rating,
    reviewCount: item.reviewCount,
    sessions: 60 + (n % 300),
    responseTime: item.expert.responseTime,
    languages: item.facets.languages,
    timezone: item.facets.timezone,
    about:
      "I spend most sessions removing options rather than adding them. Bring the situation, the constraints and what you have already tried; you leave with a decision, the reasoning behind it and what to do in the next two weeks.",
    focusAreas: item.facets.skills,
    credentials: [
      { label: `${item.facets.experienceYears} years in ${item.facets.industries[0] ?? "the field"}`, detail: "Operating and advisory roles" },
      { label: "Verified identity and professional record", detail: "Checked by the platform trust team" },
      { label: `${60 + (n % 300)} consultations delivered`, detail: "Average rating " + item.rating },
    ],
    consultationTypes: [
      { id: "diagnosis", label: "Diagnosis session", durationMinutes: 45, price: usd(rate), description: "Understand the real problem before spending money on it.", deliverable: "Written diagnosis and recommended path" },
      { id: "deep", label: "Deep dive", durationMinutes: 90, price: usd(rate * 1.8), description: "Work through the plan, numbers and trade-offs in detail.", deliverable: "Decision memo with options and risks" },
      { id: "second", label: "Second opinion", durationMinutes: 30, price: usd(rate * 0.6), description: "Pressure-test a plan or a quote you already have.", deliverable: "Short written verdict and red flags" },
    ],
    availability: dates.map((date, d) => ({
      date,
      label: date,
      slots: ["09:00", "11:00", "13:30", "15:00", "17:00"].map((time, s) => ({
        id: `${item.id}_${d}_${s}`,
        time,
        taken: (n + d * 3 + s * 5) % 4 === 0,
      })),
    })),
    preCallQuestions: [
      { id: "problem", label: "What are you trying to get done?", hint: "One or two sentences in your own words." },
      { id: "tried", label: "What have you already tried?", hint: "Helps skip the obvious suggestions." },
      { id: "constraints", label: "Budget, timeline or team constraints", hint: "Be blunt — it changes the advice." },
      { id: "decision", label: "What decision needs to come out of this call?", hint: "For example: build vs buy." },
    ],
    reviews: reviewsFor(item.id, item.rating, item.reviewCount),
    related: similarTo(item),
  };
}

/* --------------------------- consultation --------------------------- */

export function createBooking(payload: BookingRequest): BookingConfirmation {
  const expert = expertProfile(payload.expertId) ?? expertProfile("expert_1")!;
  const type =
    expert.consultationTypes.find((t) => t.id === payload.consultationTypeId) ?? expert.consultationTypes[0]!;
  return {
    reference: `CNS-${(seed(payload.slotId || payload.expertId) % 90000) + 10000}`,
    expertName: expert.name,
    consultationType: type.label,
    durationMinutes: type.durationMinutes,
    price: type.price,
    date: payload.date,
    time: payload.time,
    timezone: expert.timezone,
    meetingUrl: "https://meet.platform.mock/cns-session",
    joinInstructions: "Join from the confirmation email or your workspace calendar. Recording and notes are on by default; you can turn them off before the call.",
    agenda: [
      "Restate the problem and confirm constraints (5 min)",
      "Diagnosis and questions (20 min)",
      "Options, trade-offs and cost shape (15 min)",
      "Decision and next steps (5 min)",
    ],
  };
}

export function consultationOutcome(reference: string): ConsultationOutcome {
  return {
    reference,
    summary:
      "The stated problem was acquisition cost. The measured problem is second-month retention: acquisition is working, activation is not, and paid spend is amplifying a leak.",
    notes: [
      "Activation drops sharply after the first invite step.",
      "Two teams report different retention numbers from different sources.",
      "No owner for the onboarding surface since the last reorg.",
    ],
    recommendations: [
      { id: "r1", label: "Fix activation before spending more", body: "A four-week activation sprint is likely to beat any budget increase this quarter." },
      { id: "r2", label: "Agree one retention definition", body: "One metrics layer, agreed by finance and product, before further investment decisions." },
      { id: "r3", label: "Name an owner", body: "Onboarding needs a single accountable owner, internal or hired." },
    ],
    nextSteps: [
      { id: "n1", label: "Share funnel export for the last 90 days", owner: "You", due: "2 days" },
      { id: "n2", label: "Draft the activation scope with acceptance criteria", owner: "Expert", due: "5 days" },
      { id: "n3", label: "Decide delivery shape", owner: "Together", due: "1 week" },
    ],
    proceedOptions: [
      { id: "self", label: "Do it myself", body: "Take the written plan and run it with your own team.", cta: "Download the plan" },
      { id: "expert", label: "Hire this expert", body: "Bring the same person in to lead the work.", cta: "Discuss an engagement" },
      { id: "service", label: "Buy a service", body: "A fixed-scope, fixed-price package that matches the recommendation.", cta: "See matching services" },
      { id: "team", label: "Build a team", body: "Assemble a small squad around the plan.", cta: "See matching teams" },
      { id: "managed", label: "Managed project", body: "We run delivery end to end and you accept the outcome.", cta: "Configure a solution" },
      { id: "continue", label: "Continue consulting", body: "Keep a recurring advisory slot while you decide.", cta: "Book a follow-up" },
    ],
  };
}
