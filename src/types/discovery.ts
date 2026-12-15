/** Marketplace discovery: unified search, filters, matching and compare. */
import type { Availability, EngagementType, Money, ProviderType, VerificationLevel } from "@/types";

export type SearchMode = "talent" | "services" | "solutions" | "teams" | "experts";
export type SearchIntelligence = "keyword" | "semantic" | "ai";
export type ResultView = "grid" | "list" | "compact";

export type WorkMode = "remote" | "hybrid" | "onsite";
export type ProjectSize = "small" | "medium" | "large" | "enterprise";
export type DeliverySpeed = "express" | "standard" | "extended";
export type AiPreference = "human" | "ai_assisted" | "ai_led";
export type ExperienceBand = "junior" | "mid" | "senior" | "principal";

export type DiscoveryFacets = {
  skills: string[];
  industries: string[];
  experienceYears: number;
  experienceBand: ExperienceBand;
  verification: VerificationLevel;
  rating: number;
  priceUsd: number;
  availability: Availability;
  location: string;
  country: string;
  timezone: string;
  languages: string[];
  engagementTypes: EngagementType[];
  deliveryDays: number;
  deliverySpeed: DeliverySpeed;
  projectSize: ProjectSize;
  workMode: WorkMode;
  teamSize: number;
  aiPreference: AiPreference;
};

export type MatchReasonType =
  | "skill"
  | "industry"
  | "similar_project"
  | "availability"
  | "budget"
  | "experience"
  | "reliability";

export type MatchReason = { type: MatchReasonType; label: string };

export type ComparePoints = {
  skills: string;
  evidence: string;
  experience: string;
  outcome: string;
  reviews: string;
  price: string;
  availability: string;
  risk: string;
  timeline: string;
};

export type TalentDetail = {
  headline: string;
  providerType: ProviderType;
  completedProjects: number;
  capacityPct: number;
  hourlyRate: Money | null;
};

export type ServiceDetail = {
  cover: string;
  packages: { name: string; price: Money; deliveryDays: number }[];
  category: string;
  /** Days of the fastest package; null when the service has no package. */
  fastestDeliveryDays?: number | null;
};

export type SolutionDetail = {
  problem: string;
  outcome: string;
  capabilities: string[];
  teamRoles: string[];
  timelineWeeks: number;
  risk: "low" | "medium" | "high";
};

export type TeamDetail = {
  members: { initials: string; role: string }[];
  capacityPct: number;
  pastWork: string[];
};

export type ExpertDetail = {
  specialty: string;
  consultationRate: Money;
  responseTime: string;
};

export type DiscoveryItem = {
  id: string;
  kind: "talent" | "service" | "solution" | "team" | "expert";
  title: string;
  subtitle: string;
  providerName: string;
  initials: string;
  rating: number;
  reviewCount: number;
  price: Money | null;
  priceSuffix: string;
  matchScore: number;
  matchReasons: MatchReason[];
  /** True on a boosted (paid) result. The card must show the "Promoted" label. */
  promoted?: boolean;
  facets: DiscoveryFacets;
  compare: ComparePoints;
  talent?: TalentDetail;
  service?: ServiceDetail;
  solution?: SolutionDetail;
  team?: TeamDetail;
  expert?: ExpertDetail;
};

export type DiscoveryFilters = {
  mode: SearchMode;
  query?: string;
  intelligence?: SearchIntelligence;
  skills?: string[];
  industries?: string[];
  experience?: ExperienceBand[];
  verification?: VerificationLevel[];
  minRating?: number;
  maxPrice?: number;
  availability?: Availability[];
  country?: string[];
  timezone?: string[];
  languages?: string[];
  engagementTypes?: EngagementType[];
  deliverySpeed?: DeliverySpeed[];
  /** Quick Services: only services with a package delivered within this many days. */
  maxDeliveryDays?: number | undefined;
  projectSize?: ProjectSize[];
  workMode?: WorkMode[];
  maxTeamSize?: number;
  aiPreference?: AiPreference[];
  sort?: "match" | "rating" | "price_asc" | "price_desc" | "fastest";
  scenario?: string;
  /** 1-based page; the API default page size is 20. */
  page?: number;
};

export type FallbackAction = {
  id: string;
  label: string;
  body: string;
  kind: "budget" | "location" | "timeline" | "team" | "managed" | "sourcing" | "expert";
};

export type DiscoveryResponse = {
  items: DiscoveryItem[];
  total: number;
  page?: number;
  pageSize?: number;
  /** More pages exist after this one. */
  hasMore?: boolean;
  /** True when more matches exist than `total` reports (talent cap). */
  capped?: boolean;
  /** Total ignoring filters — used to explain "no exact match". */
  totalInMode: number;
  /** Present only when semantic search was asked for: true means keyword results were used instead. */
  mode_fallback?: boolean;
  interpretation: string | null;
  relaxedFilters: string[];
  fallbacks: FallbackAction[];
  facetCounts: {
    skills: { value: string; count: number }[];
    industries: { value: string; count: number }[];
    languages: { value: string; count: number }[];
    countries: { value: string; count: number }[];
  };
};

export type SavedItem = {
  id: string;
  kind: DiscoveryItem["kind"];
  title: string;
  subtitle: string;
  providerName: string;
  collection: string;
  savedAt: string;
};
