/**
 * Discovery dataset + filtering. Deterministic so screenshots and demos are
 * stable, and shaped exactly like the future `/discovery/search` endpoint.
 */
import type { Availability, EngagementType, Money, ProviderType, VerificationLevel } from "@/types";
import type {
  DeliverySpeed,
  DiscoveryFacets,
  DiscoveryFilters,
  DiscoveryItem,
  DiscoveryResponse,
  ExperienceBand,
  FallbackAction,
  MatchReason,
  ProjectSize,
  WorkMode,
} from "@/types/discovery";

const usd = (amount: number): Money => ({ amount, currency: "USD" });

const skillPool = [
  "React",
  "Next.js",
  "Django",
  "Node.js",
  "Data engineering",
  "dbt",
  "Experimentation",
  "Lifecycle marketing",
  "Brand identity",
  "Design systems",
  "UX research",
  "SEO",
  "Paid media",
  "Shopify",
  "Automation",
  "LLM engineering",
  "Security",
  "Cloud infrastructure",
  "Financial modelling",
  "Copywriting",
];

const industryPool = [
  "E-commerce",
  "Fintech",
  "Healthcare",
  "Education",
  "Logistics",
  "Real estate",
  "Media",
  "Public sector",
  "SaaS",
];

const languagePool = ["English", "Arabic", "French", "German", "Spanish"];

const places = [
  { location: "Cairo, EG", country: "Egypt", timezone: "GMT+3" },
  { location: "Riyadh, SA", country: "Saudi Arabia", timezone: "GMT+3" },
  { location: "Dubai, AE", country: "United Arab Emirates", timezone: "GMT+4" },
  { location: "Amman, JO", country: "Jordan", timezone: "GMT+3" },
  { location: "Berlin, DE", country: "Germany", timezone: "GMT+1" },
  { location: "London, UK", country: "United Kingdom", timezone: "GMT+0" },
  { location: "Lisbon, PT", country: "Portugal", timezone: "GMT+0" },
  { location: "Austin, US", country: "United States", timezone: "GMT-6" },
];

const availabilities: Availability[] = ["available", "limited", "booked", "available"];
const verifications: VerificationLevel[] = ["identity", "business", "enterprise", "email"];
const workModes: WorkMode[] = ["remote", "hybrid", "onsite"];
const projectSizes: ProjectSize[] = ["small", "medium", "large", "enterprise"];
const aiPreferences = ["human", "ai_assisted", "ai_led"] as const;

/** Tiny deterministic hash so every record is stable across reloads. */
function seed(value: string): number {
  let h = 0;
  for (let i = 0; i < value.length; i += 1) h = (h * 31 + value.charCodeAt(i)) % 100000;
  return h;
}

const pick = <T,>(list: T[], n: number): T => list[n % list.length]!;
const pickMany = <T,>(list: T[], n: number, count: number): T[] =>
  Array.from({ length: count }, (_, i) => list[(n + i * 3) % list.length]!).filter(
    (value, i, arr) => arr.indexOf(value) === i,
  );

function bandFor(years: number): ExperienceBand {
  if (years < 3) return "junior";
  if (years < 7) return "mid";
  if (years < 12) return "senior";
  return "principal";
}

function speedFor(days: number): DeliverySpeed {
  if (days <= 10) return "express";
  if (days <= 30) return "standard";
  return "extended";
}

function initialsOf(name: string) {
  return name
    .split(" ")
    .map((p) => p[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();
}

function facetsFor(id: string, options: { price: number; teamSize: number; deliveryDays: number }): DiscoveryFacets {
  const n = seed(id);
  const place = pick(places, n);
  const years = 2 + (n % 16);
  return {
    skills: pickMany(skillPool, n, 4),
    industries: pickMany(industryPool, n, 2),
    experienceYears: years,
    experienceBand: bandFor(years),
    verification: pick(verifications, n),
    rating: Number((4.2 + ((n % 8) / 10)).toFixed(1)) > 5 ? 5 : Number((4.2 + ((n % 8) / 10)).toFixed(1)),
    priceUsd: options.price,
    availability: pick(availabilities, n),
    location: place.location,
    country: place.country,
    timezone: place.timezone,
    languages: pickMany(languagePool, n, 2),
    engagementTypes: pickMany(
      ["talent_hire", "service", "consultation", "solution", "team", "managed_outcome", "retainer"] as EngagementType[],
      n,
      3,
    ),
    deliveryDays: options.deliveryDays,
    deliverySpeed: speedFor(options.deliveryDays),
    projectSize: pick(projectSizes, n),
    workMode: pick(workModes, n),
    teamSize: options.teamSize,
    aiPreference: pick([...aiPreferences], n),
  };
}

function reasonsFor(id: string, facets: DiscoveryFacets): MatchReason[] {
  const n = seed(id);
  const all: MatchReason[] = [
    { type: "skill", label: `${facets.skills.slice(0, 2).join(" + ")} match your problem statement` },
    { type: "industry", label: `Has shipped in ${facets.industries[0] ?? "your industry"}` },
    { type: "similar_project", label: `Delivered ${3 + (n % 7)} similar engagements` },
    { type: "availability", label: facets.availability === "available" ? "Can start this week" : "Opens up in 2 weeks" },
    { type: "budget", label: `Typical engagements land near $${facets.priceUsd.toLocaleString()}` },
    { type: "experience", label: `${facets.experienceYears} years in this exact problem space` },
    { type: "reliability", label: `${90 + (n % 10)}% of outcomes verified on acceptance` },
  ];
  return all.filter((_, i) => (n + i) % 7 !== 0).slice(0, 5);
}

const talentNames = [
  "Yousef Amin",
  "Sara Nabil",
  "Karim Fathy",
  "Lina Haddad",
  "Omar Shafik",
  "Nour El Sayed",
  "Hana Darwish",
  "Tarek Mansour",
  "Maya Rahal",
  "Adam Kessler",
  "Rania Aziz",
  "Fadi Nassar",
];

const talentHeadlines = [
  "Revenue-focused growth engineer",
  "Analytics engineer for messy data",
  "Conversion-led product designer",
  "Full-stack engineer for regulated products",
  "Lifecycle and retention strategist",
  "Platform engineer for scale-ups",
];

const serviceTitles = [
  "Activation funnel diagnosis",
  "Design system foundation",
  "Warehouse and metrics layer",
  "Shopify store performance overhaul",
  "Paid acquisition reset",
  "Security review and hardening",
  "Onboarding redesign sprint",
  "Brand identity system",
  "AI support assistant build",
  "Checkout conversion sprint",
];

const solutionSpecs = [
  { title: "Churn reduction program", problem: "Customers cancel in month two", outcome: "Cut logo churn 20% in 90 days", category: "Retention" },
  { title: "Launch-ready MVP", problem: "Idea validated, nothing built", outcome: "Shipped MVP with first 100 users", category: "Build" },
  { title: "Compliance readiness", problem: "Enterprise deals blocked by security review", outcome: "Evidence pack and passed vendor review", category: "Trust" },
  { title: "Demand engine rebuild", problem: "Pipeline flat for two quarters", outcome: "Qualified pipeline up 40%", category: "Growth" },
  { title: "Operations automation", problem: "Manual back-office eats the week", outcome: "60% of manual steps automated", category: "Operations" },
  { title: "Data trust reset", problem: "Nobody believes the dashboards", outcome: "Governed metrics every team agrees on", category: "Data" },
];

const teamSpecs = [
  { name: "Squad Meridian", focus: "Full-stack product delivery" },
  { name: "Signal Data Pod", focus: "Analytics and experimentation" },
  { name: "Northlight Studio", focus: "Product design for B2B SaaS" },
  { name: "Atlas Platform Crew", focus: "Infrastructure and reliability" },
  { name: "Harbor Growth Unit", focus: "Lifecycle and paid growth" },
  { name: "Vantage Trust Team", focus: "Security and compliance delivery" },
];

const expertSpecialties = [
  "Marketplace pricing strategy",
  "Retention economics",
  "Regulated fintech architecture",
  "Enterprise procurement readiness",
  "AI product strategy",
  "Supply chain analytics",
];

const teamRoles = ["Product lead", "Engineer", "Designer", "Data analyst", "QA", "Delivery manager"];

function compareFor(item: {
  id: string;
  facets: DiscoveryFacets;
  outcome: string;
  timeline: string;
  risk: string;
  rating: number;
  reviewCount: number;
  price: string;
}) {
  const n = seed(item.id);
  return {
    skills: item.facets.skills.join(", "),
    evidence: `${2 + (n % 6)} verified proof-of-work records`,
    experience: `${item.facets.experienceYears} years · ${item.facets.experienceBand}`,
    outcome: item.outcome,
    reviews: `${item.rating} from ${item.reviewCount} reviews`,
    price: item.price,
    availability:
      item.facets.availability === "available"
        ? "Starts this week"
        : item.facets.availability === "limited"
          ? "Limited capacity"
          : "Booked",
    risk: item.risk,
    timeline: item.timeline,
  };
}

function buildTalent(): DiscoveryItem[] {
  return Array.from({ length: 14 }, (_, i) => {
    const id = `talent_${i + 1}`;
    const n = seed(id);
    const name = pick(talentNames, i);
    const rate = 45 + (n % 12) * 10;
    const facets = facetsFor(id, { price: rate, teamSize: 1, deliveryDays: 7 + (n % 25) });
    const types: ProviderType[] = ["freelancer", "specialist", "consultant", "expert"];
    const rating = facets.rating;
    const reviewCount = 12 + (n % 140);
    return {
      id,
      kind: "talent" as const,
      title: name,
      subtitle: pick(talentHeadlines, n),
      providerName: name,
      initials: initialsOf(name),
      rating,
      reviewCount,
      price: usd(rate),
      priceSuffix: "/hr",
      matchScore: 68 + (n % 31),
      matchReasons: reasonsFor(id, facets),
      facets,
      talent: {
        headline: pick(talentHeadlines, n),
        providerType: pick(types, n),
        completedProjects: 8 + (n % 90),
        capacityPct: 20 + (n % 70),
        hourlyRate: usd(rate),
      },
      compare: compareFor({
        id,
        facets,
        outcome: "Individually accountable for the agreed outcome",
        timeline: `${facets.deliveryDays} days typical engagement`,
        risk: facets.availability === "booked" ? "Capacity risk" : "Low",
        rating,
        reviewCount,
        price: `$${rate}/hr`,
      }),
    };
  });
}

function buildServices(): DiscoveryItem[] {
  return Array.from({ length: 12 }, (_, i) => {
    const id = `service_${i + 1}`;
    const n = seed(id);
    const base = 1200 + (n % 24) * 500;
    const days = 5 + (n % 40);
    const facets = facetsFor(id, { price: base, teamSize: 1 + (n % 4), deliveryDays: days });
    const provider = pick(talentNames, n);
    const rating = facets.rating;
    const reviewCount = 6 + (n % 60);
    return {
      id,
      kind: "service" as const,
      title: i >= serviceTitles.length ? `${pick(serviceTitles, i)} (extended)` : pick(serviceTitles, i),
      subtitle: `Fixed scope, fixed price, delivered in ${days} days.`,
      providerName: provider,
      initials: initialsOf(provider),
      rating,
      reviewCount,
      price: usd(base),
      priceSuffix: "from",
      matchScore: 64 + (n % 34),
      matchReasons: reasonsFor(id, facets),
      facets,
      service: {
        cover: `${pick(industryPool, n)} · ${pick(skillPool, n)}`,
        category: pick(["Growth", "Design", "Data", "Engineering", "Trust"], n),
        packages: [
          { name: "Essential", price: usd(base), deliveryDays: days },
          { name: "Standard", price: usd(Math.round(base * 1.8)), deliveryDays: days + 7 },
          { name: "Full outcome", price: usd(Math.round(base * 3)), deliveryDays: days + 21 },
        ],
      },
      compare: compareFor({
        id,
        facets,
        outcome: "Defined deliverable accepted before release of funds",
        timeline: `${days} days`,
        risk: days > 30 ? "Scope drift risk" : "Low",
        rating,
        reviewCount,
        price: `From $${base.toLocaleString()}`,
      }),
    };
  });
}

function buildSolutions(): DiscoveryItem[] {
  return Array.from({ length: 8 }, (_, i) => {
    const base = pick(solutionSpecs, i);
    const spec =
      i >= solutionSpecs.length
        ? { ...base, title: `${base.title} — enterprise rollout` }
        : base;
    const id = `solution_${i + 1}`;
    const n = seed(id);
    const budget = 12000 + (n % 20) * 2000;
    const weeks = 6 + (n % 14);
    const facets = facetsFor(id, { price: budget, teamSize: 3 + (n % 5), deliveryDays: weeks * 7 });
    const risks = ["low", "medium", "high"] as const;
    const rating = facets.rating;
    const reviewCount = 4 + (n % 30);
    return {
      id,
      kind: "solution" as const,
      title: spec.title,
      subtitle: spec.outcome,
      providerName: `${spec.category} solution team`,
      initials: initialsOf(spec.title),
      rating,
      reviewCount,
      price: usd(budget),
      priceSuffix: "from",
      matchScore: 62 + (n % 36),
      matchReasons: reasonsFor(id, facets),
      facets,
      solution: {
        problem: spec.problem,
        outcome: spec.outcome,
        capabilities: pickMany(skillPool, n, 4),
        teamRoles: pickMany(teamRoles, n, 3),
        timelineWeeks: weeks,
        risk: pick([...risks], n),
      },
      compare: compareFor({
        id,
        facets,
        outcome: spec.outcome,
        timeline: `${weeks} weeks`,
        risk: `${pick([...risks], n)} delivery risk`,
        rating,
        reviewCount,
        price: `From $${budget.toLocaleString()}`,
      }),
    };
  });
}

function buildTeams(): DiscoveryItem[] {
  return Array.from({ length: 8 }, (_, i) => {
    const baseSpec = pick(teamSpecs, i);
    const spec =
      i >= teamSpecs.length ? { ...baseSpec, name: `${baseSpec.name} II` } : baseSpec;
    const id = `team_${i + 1}`;
    const n = seed(id);
    const size = 3 + (n % 6);
    const price = 9000 + (n % 16) * 1500;
    const facets = facetsFor(id, { price, teamSize: size, deliveryDays: 21 + (n % 40) });
    const rating = facets.rating;
    const reviewCount = 5 + (n % 40);
    return {
      id,
      kind: "team" as const,
      title: spec.name,
      subtitle: spec.focus,
      providerName: spec.name,
      initials: initialsOf(spec.name),
      rating,
      reviewCount,
      price: usd(price),
      priceSuffix: "from",
      matchScore: 66 + (n % 32),
      matchReasons: reasonsFor(id, facets),
      facets,
      team: {
        members: Array.from({ length: size }, (_, m) => ({
          initials: initialsOf(pick(talentNames, n + m * 5)),
          role: pick(teamRoles, n + m),
        })),
        capacityPct: 25 + (n % 65),
        pastWork: [
          `${pick(industryPool, n)} platform rebuild`,
          `${pick(industryPool, n + 3)} analytics programme`,
        ],
      },
      compare: compareFor({
        id,
        facets,
        outcome: "Team-level accountability with a named delivery lead",
        timeline: `${3 + (n % 6)} months typical`,
        risk: facets.availability === "booked" ? "Capacity risk" : "Medium",
        rating,
        reviewCount,
        price: `From $${price.toLocaleString()}`,
      }),
    };
  });
}

function buildExperts(): DiscoveryItem[] {
  return Array.from({ length: 8 }, (_, i) => {
    const id = `expert_${i + 1}`;
    const n = seed(id);
    const name = pick(talentNames, n + 4);
    const rate = 180 + (n % 10) * 40;
    const facets = facetsFor(id, { price: rate, teamSize: 1, deliveryDays: 3 });
    const rating = facets.rating;
    const reviewCount = 15 + (n % 90);
    return {
      id,
      kind: "expert" as const,
      title: name,
      subtitle: pick(expertSpecialties, i),
      providerName: name,
      initials: initialsOf(name),
      rating,
      reviewCount,
      price: usd(rate),
      priceSuffix: "/session",
      matchScore: 70 + (n % 29),
      matchReasons: reasonsFor(id, facets),
      facets,
      expert: {
        specialty: pick(expertSpecialties, i),
        consultationRate: usd(rate),
        responseTime: `${1 + (n % 8)}h median response`,
      },
      compare: compareFor({
        id,
        facets,
        outcome: "Diagnosis, second opinion and a decision you can act on",
        timeline: "60–90 minute session",
        risk: "Low",
        rating,
        reviewCount,
        price: `$${rate}/session`,
      }),
    };
  });
}

const datasets: Record<string, DiscoveryItem[]> = {
  talent: buildTalent(),
  services: buildServices(),
  solutions: buildSolutions(),
  teams: buildTeams(),
  experts: buildExperts(),
};

export const allDiscoveryItems = Object.values(datasets).flat();

export const discoveryFilterOptions = {
  skills: skillPool,
  industries: industryPool,
  languages: languagePool,
  countries: places.map((p) => p.country),
  timezones: Array.from(new Set(places.map((p) => p.timezone))),
};

function matchesQuery(item: DiscoveryItem, query: string) {
  const haystack = [
    item.title,
    item.subtitle,
    item.providerName,
    item.facets.skills.join(" "),
    item.facets.industries.join(" "),
    item.solution?.problem ?? "",
    item.expert?.specialty ?? "",
  ]
    .join(" ")
    .toLowerCase();
  return query
    .toLowerCase()
    .split(/\s+/)
    .filter((word) => word.length > 2)
    .some((word) => haystack.includes(word));
}

type Predicate = { id: string; label: string; test: (item: DiscoveryItem) => boolean };

function predicatesFor(filters: DiscoveryFilters): Predicate[] {
  const list: Predicate[] = [];
  const has = <T,>(v: T[] | undefined): v is T[] => Array.isArray(v) && v.length > 0;

  if (has(filters.skills)) list.push({ id: "skills", label: "skills", test: (i) => filters.skills!.some((s) => i.facets.skills.includes(s)) });
  if (has(filters.industries)) list.push({ id: "industries", label: "industry", test: (i) => filters.industries!.some((s) => i.facets.industries.includes(s)) });
  if (has(filters.experience)) list.push({ id: "experience", label: "experience", test: (i) => filters.experience!.includes(i.facets.experienceBand) });
  if (has(filters.verification)) list.push({ id: "verification", label: "verification", test: (i) => filters.verification!.includes(i.facets.verification) });
  if (typeof filters.minRating === "number" && filters.minRating > 0)
    list.push({ id: "minRating", label: "rating", test: (i) => i.facets.rating >= filters.minRating! });
  if (typeof filters.maxPrice === "number")
    list.push({ id: "maxPrice", label: "budget", test: (i) => i.facets.priceUsd <= filters.maxPrice! });
  if (has(filters.availability)) list.push({ id: "availability", label: "availability", test: (i) => filters.availability!.includes(i.facets.availability) });
  if (has(filters.country)) list.push({ id: "country", label: "location", test: (i) => filters.country!.includes(i.facets.country) });
  if (has(filters.timezone)) list.push({ id: "timezone", label: "timezone", test: (i) => filters.timezone!.includes(i.facets.timezone) });
  if (has(filters.languages)) list.push({ id: "languages", label: "language", test: (i) => filters.languages!.some((l) => i.facets.languages.includes(l)) });
  if (has(filters.engagementTypes))
    list.push({ id: "engagementTypes", label: "engagement type", test: (i) => filters.engagementTypes!.some((e) => i.facets.engagementTypes.includes(e)) });
  if (has(filters.deliverySpeed)) list.push({ id: "deliverySpeed", label: "delivery speed", test: (i) => filters.deliverySpeed!.includes(i.facets.deliverySpeed) });
  if (has(filters.projectSize)) list.push({ id: "projectSize", label: "project size", test: (i) => filters.projectSize!.includes(i.facets.projectSize) });
  if (has(filters.workMode)) list.push({ id: "workMode", label: "work mode", test: (i) => filters.workMode!.includes(i.facets.workMode) });
  if (typeof filters.maxTeamSize === "number")
    list.push({ id: "maxTeamSize", label: "team size", test: (i) => i.facets.teamSize <= filters.maxTeamSize! });
  if (has(filters.aiPreference)) list.push({ id: "aiPreference", label: "AI/human mix", test: (i) => filters.aiPreference!.includes(i.facets.aiPreference) });
  return list;
}

function sortItems(items: DiscoveryItem[], sort: DiscoveryFilters["sort"]) {
  const copy = [...items];
  switch (sort) {
    case "rating":
      return copy.sort((a, b) => b.rating - a.rating);
    case "price_asc":
      return copy.sort((a, b) => a.facets.priceUsd - b.facets.priceUsd);
    case "price_desc":
      return copy.sort((a, b) => b.facets.priceUsd - a.facets.priceUsd);
    case "fastest":
      return copy.sort((a, b) => a.facets.deliveryDays - b.facets.deliveryDays);
    default:
      return copy.sort((a, b) => b.matchScore - a.matchScore);
  }
}

function countFacet(items: DiscoveryItem[], get: (i: DiscoveryItem) => string[]) {
  const counts = new Map<string, number>();
  for (const item of items) for (const value of get(item)) counts.set(value, (counts.get(value) ?? 0) + 1);
  return [...counts.entries()]
    .map(([value, count]) => ({ value, count }))
    .sort((a, b) => b.count - a.count);
}

const fallbackLibrary: FallbackAction[] = [
  { id: "budget", kind: "budget", label: "Expand the budget", body: "Raising the ceiling by ~20% brings matching providers into range." },
  { id: "location", kind: "location", label: "Open up location", body: "Allow nearby timezones and remote delivery." },
  { id: "timeline", kind: "timeline", label: "Extend the timeline", body: "A few extra weeks unlocks providers with proven results." },
  { id: "team", kind: "team", label: "Build a team instead", body: "Combine two or three specialists into one accountable squad." },
  { id: "managed", kind: "managed", label: "Try a managed outcome", body: "We assemble and run delivery; you accept the result." },
  { id: "sourcing", kind: "sourcing", label: "Request sourcing", body: "We recruit and vet against your exact brief within 5 days." },
  { id: "expert", kind: "expert", label: "Talk to an expert first", body: "A 60-minute diagnosis often reshapes the requirement." },
];

export function searchDiscovery(filters: DiscoveryFilters): DiscoveryResponse {
  const pool = datasets[filters.mode] ?? datasets["talent"]!;
  const query = (filters.query ?? "").trim();
  const predicates = predicatesFor(filters);

  const queried = query ? pool.filter((item) => matchesQuery(item, query)) : pool;
  const base = query && queried.length === 0 ? pool : queried;

  let items = base.filter((item) => predicates.every((p) => p.test(item)));
  const relaxedFilters: string[] = [];

  // Never a dead end: progressively drop the narrowest filters and label them.
  if (items.length === 0 && predicates.length > 0) {
    const kept = [...predicates];
    while (kept.length > 0 && items.length === 0) {
      const dropped = kept.pop()!;
      relaxedFilters.push(dropped.label);
      items = base.filter((item) => kept.every((p) => p.test(item)));
    }
  }

  const intelligence = filters.intelligence ?? "keyword";
  const interpretation =
    query && intelligence !== "keyword"
      ? intelligence === "ai"
        ? `Reading this as a goal: ${query}. Ranking by evidence of similar outcomes, availability and budget fit.`
        : `Matching on meaning, not just words — including related skills for “${query}”.`
      : null;

  const sorted = sortItems(items, filters.sort);

  return {
    items: sorted,
    total: sorted.length,
    totalInMode: pool.length,
    interpretation,
    relaxedFilters,
    fallbacks: relaxedFilters.length > 0 || sorted.length === 0 ? fallbackLibrary : [],
    facetCounts: {
      skills: countFacet(pool, (i) => i.facets.skills).slice(0, 12),
      industries: countFacet(pool, (i) => i.facets.industries),
      languages: countFacet(pool, (i) => i.facets.languages),
      countries: countFacet(pool, (i) => [i.facets.country]),
    },
  };
}

/** Hard "no results at all" response for demoing the recovery surface. */
export function emptyDiscoveryResponse(mode: DiscoveryFilters["mode"]): DiscoveryResponse {
  const base = searchDiscovery({ mode });
  return { ...base, items: [], total: 0, relaxedFilters: [], fallbacks: fallbackLibrary };
}
