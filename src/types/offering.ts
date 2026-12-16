/**
 * Offering surfaces: talent profiles, services, solutions, teams, experts and
 * consultations. These are the "product" shapes behind every detail page.
 */
import type { Availability, Money, ProviderType, VerificationLevel } from "@/types";
import type { DiscoveryItem } from "@/types/discovery";

export type OfferingKind = DiscoveryItem["kind"];

export type CaseStudy = {
  id: string;
  title: string;
  client: string;
  industry: string;
  problem: string;
  context: string;
  role: string;
  approach: string[];
  deliverables: string[];
  technology: string[];
  result: string;
  metrics: { label: string; value: string; delta?: string }[];
  evidence: { label: string; type: "document" | "dashboard" | "repository" | "reference" }[];
  verification: { status: "verified" | "client_confirmed" | "self_reported"; verifiedBy: string; at: string };
};

export type ReviewEntry = {
  id: string;
  author: string;
  role: string;
  rating: number;
  at: string;
  body: string;
  outcome: string;
};

export type VerifiedSkill = { name: string; level: number; verifiedBy: string };

export type WorkHistoryEntry = {
  id: string;
  title: string;
  client: string;
  period: string;
  engagement: string;
  outcome: string;
  rating: number;
};

export type RateCard = { label: string; price: Money; note: string };

export type SimilarRef = {
  id: string;
  slug: string;
  kind: OfferingKind;
  title: string;
  subtitle: string;
  rating: number;
  price: Money | null;
  priceSuffix: string;
};

export type TalentProfile = {
  id: string;
  slug: string;
  name: string;
  title: string;
  providerType: ProviderType;
  verification: VerificationLevel;
  availability: Availability;
  location: string;
  timezone: string;
  languages: string[];
  rating: number;
  reviewCount: number;
  completedProjects: number;
  responseTime: string;
  successRate: number;
  repeatHireRate: number;
  about: string;
  skills: string[];
  verifiedSkills: VerifiedSkill[];
  caseStudies: CaseStudy[];
  portfolio: { id: string; title: string; category: string; summary: string }[];
  services: { id: string; slug: string; title: string; price: Money; deliveryDays: number }[];
  workHistory: WorkHistoryEntry[];
  outcomes: { label: string; value: string }[];
  reviews: ReviewEntry[];
  availabilityDetail: { capacityPct: number; hoursPerWeek: number; nextOpening: string; workMode: string };
  rates: RateCard[];
  similar: SimilarRef[];
};

export type ServicePackage = {
  id: "basic" | "standard" | "premium";
  name: string;
  price: Money;
  deliveryDays: number;
  revisions: number;
  summary: string;
  deliverables: string[];
};

export type ServiceAddon = {
  id: string;
  label: string;
  price: Money;
  deliveryDays: number;
  description: string;
};

export type ServiceOffering = {
  id: string;
  slug: string;
  title: string;
  category: string;
  summary: string;
  description: string;
  gallery: { id: string; caption: string; tone: string }[];
  provider: {
    id: string;
    slug: string;
    name: string;
    title: string;
    rating: number;
    reviewCount: number;
    verification: VerificationLevel;
    responseTime: string;
  };
  rating: number;
  reviewCount: number;
  deliverables: string[];
  packages: ServicePackage[];
  addons: ServiceAddon[];
  requirements: string[];
  process: { label: string; body: string }[];
  faq: { question: string; answer: string }[];
  examples: { id: string; title: string; result: string }[];
  reviews: ReviewEntry[];
  related: SimilarRef[];
  customization: {
    unitLabel: string;
    unitPrice: Money;
    maxUnits: number;
    rushSurchargePct: number;
    extendedDiscountPct: number;
  };
};

export type SolutionMilestone = {
  id: string;
  label: string;
  weeks: number;
  outcome: string;
  deliverables: string[];
};

export type SolutionOffering = {
  id: string;
  slug: string;
  title: string;
  problem: string;
  desiredOutcome: string;
  recommendation: string;
  includedServices: { id: string; slug: string; title: string; price: Money }[];
  roles: { role: string; count: number; allocationPct: number }[];
  team: { name: string; focus: string; teamId: string };
  timelineWeeks: number;
  milestones: SolutionMilestone[];
  pricing: { base: Money; band: { low: Money; high: Money }; model: string };
  assumptions: string[];
  dependencies: string[];
  acceptanceCriteria: string[];
  risks: { label: string; severity: "low" | "medium" | "high"; mitigation: string }[];
  expectedOutcome: { label: string; value: string }[];
  addons: ServiceAddon[];
  related: SimilarRef[];
};

export type TeamProfile = {
  id: string;
  slug: string;
  name: string;
  focus: string;
  about: string;
  verification: VerificationLevel;
  rating: number;
  reviewCount: number;
  members: { id: string; name: string; initials: string; role: string; skills: string[]; years: number }[];
  skills: string[];
  industries: string[];
  pastProjects: { id: string; title: string; industry: string; outcome: string; duration: string }[];
  capacity: { availablePct: number; hoursPerWeek: number; nextOpening: string };
  availability: Availability;
  pricing: { monthly: Money; sprint: Money; note: string };
  performance: { label: string; value: string }[];
  reviews: ReviewEntry[];
  related: SimilarRef[];
};

export type ConsultationType = {
  id: string;
  label: string;
  durationMinutes: number;
  price: Money;
  description: string;
  deliverable: string;
};

export type ExpertProfile = {
  id: string;
  slug: string;
  name: string;
  title: string;
  specialty: string;
  verification: VerificationLevel;
  rating: number;
  reviewCount: number;
  sessions: number;
  responseTime: string;
  languages: string[];
  timezone: string;
  about: string;
  focusAreas: string[];
  credentials: { label: string; detail: string }[];
  consultationTypes: ConsultationType[];
  availability: { date: string; label: string; slots: { id: string; time: string; taken: boolean }[] }[];
  preCallQuestions: { id: string; label: string; hint: string }[];
  reviews: ReviewEntry[];
  related: SimilarRef[];
};

export type BookingRequest = {
  expertId: string;
  consultationTypeId: string;
  slotId: string;
  date: string;
  time: string;
  answers: Record<string, string>;
  email: string;
  /** How the session is billed. The server defaults to per_slot. */
  metering?: "per_slot" | "per_minute";
};

export type BookingConfirmation = {
  reference: string;
  expertName: string;
  consultationType: string;
  durationMinutes: number;
  price: Money;
  date: string;
  time: string;
  timezone: string;
  meetingUrl: string;
  joinInstructions: string;
  agenda: string[];
  /** Real API: the booking waits for payment (Spec 11). The mock leaves it out. */
  paymentRequired?: boolean;
};

export type ConsultationOutcome = {
  reference: string;
  summary: string;
  notes: string[];
  recommendations: { id: string; label: string; body: string }[];
  nextSteps: { id: string; label: string; owner: string; due: string }[];
  proceedOptions: {
    id: "self" | "expert" | "service" | "team" | "managed" | "continue";
    label: string;
    body: string;
    cta: string;
  }[];
};
