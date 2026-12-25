/** Freelancer operating system domain types (Talent Network + Business OS + Career OS). */

export type Trend = "up" | "down" | "flat";

export type FreelancerMetric = {
  id: string;
  label: string;
  value: string;
  delta?: string;
  tone?: "neutral" | "success" | "warning" | "error";
  hint?: string;
};

export type Deadline = {
  id: string;
  project: string;
  client: string;
  milestone: string;
  dueAt: string;
  daysLeft: number;
  risk: "low" | "medium" | "high";
};

export type AIRecommendation = {
  id: string;
  kind:
    | "opportunity"
    | "pricing"
    | "proposal"
    | "follow_up"
    | "skill"
    | "service"
    | "capacity"
    | "client_risk"
    | "project_risk";
  title: string;
  rationale: string;
  impact: string;
  confidence: number;
  requiresConfirmation: boolean;
  action: string;
};

export type FreelancerOverview = {
  headline: string;
  metrics: FreelancerMetric[];
  revenue: { month: string; earned: number; pipeline: number }[];
  activeProjects: { id: string; name: string; client: string; progress: number; state: string }[];
  deadlines: Deadline[];
  utilisationPct: number;
  capacityHours: { committed: number; available: number };
  winRatePct: number;
  repeatClientsPct: number;
  availability: "available" | "limited" | "booked";
  reputationScore: number;
  recommendations: AIRecommendation[];
};

export type ClientRisk = "low" | "medium" | "high";

export type Opportunity = {
  id: string;
  title: string;
  summary: string;
  engagementType: string;
  matchScore: number;
  whyMatched: string[];
  budget: { min: number; max: number; currency: string; model: string; text?: string };
  timeline: string;
  startsAt: string;
  /** `verified`, `hires` and `rating` are absent for a client with no history. */
  client: { name: string; type: string; country: string; verified?: boolean; hires?: number; rating?: number };
  /** Only present when a rule produced it, always with its reasons. */
  clientRisk?: ClientRisk | undefined;
  clientRiskReasons?: string[] | undefined;
  similarPastWork: { title: string; outcome: string }[];
  availabilityFit: { fits: boolean; note: string; hoursPerWeek: number };
  status: "new" | "saved" | "accepted" | "ignored";
  postedAt: string;
  skills: string[];
};

export type MatchPreferences = {
  minBudget: number;
  hoursPerWeek: number;
  engagementTypes: string[];
  industries: string[];
  autoMatch: boolean;
};

export type ProposalDoc = {
  id: string;
  opportunityId: string;
  opportunityTitle: string;
  client: string;
  status:
    | "draft"
    | "sent"
    | "viewed"
    | "shortlisted"
    | "won"
    | "lost"
    | "withdrawn"
    | "accepted"
    | "rejected"
    | "not_selected"
    | "expired";
  value: number;
  currency: string;
  sentAt: string | null;
  scope: string[];
  approach: string[];
  timeline: { phase: string; duration: string; output: string }[];
  price: { line: string; amount: number }[];
  evidence: string[];
  caseStudies: string[];
  terms: string[];
  aiNotes: string[];
};

export type ServicePackage = {
  id: string;
  name: string;
  price: number;
  deliveryDays: number;
  revisions: number;
  includes: string[];
};

export type FreelancerService = {
  id: string;
  title: string;
  slug: string;
  description: string;
  category: string;
  skills: string[];
  deliverables: string[];
  packages: ServicePackage[];
  addOns: { name: string; price: number; days: number }[];
  timeline: string;
  requirements: string[];
  faq: { q: string; a: string }[];
  portfolio: string[];
  status: "draft" | "review" | "published" | "paused";
  stats: { views: number; orders: number; conversionPct: number; rating: number };
  /** Staff review result for the owner. `state` is null when nothing needs the owner's attention. */
  moderation?: {
    state: { key: "in_review" | "rejected"; labelEn: string; labelAr: string; reason: string } | null;
  } | null;
};

export type PricingIntelligence = {
  suggestedRange: { min: number; max: number; currency: string };
  recommended: number;
  marketPercentile: number;
  historicalWinRatePct: number;
  demandIndex: number;
  complexityIndex: number;
  urgencyIndex: number;
  availabilityIndex: number;
  drivers: { label: string; effect: string }[];
  reasoning: string;
};

export type FreelancerProject = {
  id: string;
  name: string;
  client: string;
  engagementType: string;
  state: "kickoff" | "in_progress" | "qa" | "client_review" | "accepted";
  progress: number;
  budget: number;
  paid: number;
  startedAt: string;
  dueAt: string;
  health: "on_track" | "at_risk" | "blocked";
  milestones: { id: string; name: string; due: string; status: string; amount: number }[];
  deliverables: { name: string; status: string }[];
  risks: string[];
  outcomeTargets: { metric: string; target: string; current: string }[];
  activity: { at: string; text: string }[];
};

export type Lead = {
  id: string;
  name: string;
  company: string;
  source: string;
  stage: "new" | "qualified" | "proposal" | "negotiation" | "won" | "lost";
  value: number;
  nextStep: string;
  nextStepAt: string;
  notes: string[];
};

export type ClientRecord = {
  id: string;
  name: string;
  company: string;
  since: string;
  projects: number;
  lifetimeValue: number;
  lastEngagement: string;
  satisfaction: number;
  risk: ClientRisk;
  paymentStatus: "current" | "pending" | "overdue";
  notes: string[];
};

export type Invoice = {
  id: string;
  number: string;
  client: string;
  project: string;
  amount: number;
  currency: string;
  issuedAt: string;
  dueAt: string;
  status: "draft" | "sent" | "paid" | "overdue";
};

export type Earnings = {
  totals: { revenue: number; pending: number; available: number; paid: number; fees: number };
  currency: string;
  byMonth: { month: string; gross: number; fees: number; net: number }[];
  payouts: { id: string; at: string; amount: number; method: string; status: string }[];
  invoices: Invoice[];
  taxNote: string;
};

export type FreelancerAnalytics = {
  revenue: { month: string; value: number }[];
  /** Currency of revenue and averageProject. Null when there is no provider profile. */
  currency: string | null;
  /** Every figure below is null when there is nothing to measure. Null means "no data", not 0. */
  winRatePct: number | null;
  conversionPct: number | null;
  averageProject: number | null;
  retentionPct: number | null;
  utilisationPct: number | null;
  responseTimeHours: number | null;
  rating: number | null;
  outcomePerformance: { metric: string; value: string; benchmark: string }[];
  funnel: { stage: string; count: number }[];
};

export type AvailabilityPlan = {
  status: "available" | "limited" | "booked";
  hoursPerWeek: number;
  committedHours: number;
  timezone: string;
  weekly: { day: string; hours: number }[];
  preferredEngagements: string[];
  vacations: { from: string; to: string; label: string }[];
  blockedDates: string[];
};

export type CapacityPlan = {
  utilisationPct: number;
  overbooked: boolean;
  workload: { project: string; hoursPerWeek: number; until: string }[];
  forecast: { week: string; committed: number; capacity: number }[];
  advice: string[];
};

export type PortfolioItem = {
  id: string;
  title: string;
  client: string;
  cover: string;
  summary: string;
  skills: string[];
  outcomes: { metric: string; value: string }[];
  verified: boolean;
  year: string;
};

export type CaseStudy = {
  id: string;
  title: string;
  client: string;
  problem: string;
  approach: string[];
  result: string;
  metrics: { metric: string; value: string }[];
  proof: string[];
  published: boolean;
};

export type SkillRecord = {
  id: string;
  name: string;
  level: "learning" | "working" | "strong" | "expert";
  verified: boolean;
  demandIndex: number;
  ratePremiumPct: number;
  evidence: string[];
};

export type Reputation = {
  score: number;
  level: string;
  verification: string;
  breakdown: { label: string; value: number }[];
  complexityAdjusted: number;
  clientSatisfaction: number;
  history: { month: string; score: number }[];
  signals: { label: string; detail: string; tone: "positive" | "watch" }[];
  reviews: {
    id: string;
    client: string;
    project: string;
    rating: number;
    at: string;
    outcome: string;
    body: string;
    reply?: string;
  }[];
};

export type GrowthPlan = {
  /** `rank` and `percentile` are null until a ranking is computed. */
  position: { rank: string | null; percentile: number | null; category: string };
  skillGaps: { skill: string; gap: string; demand: number }[];
  marketDemand: { area: string; index: number; trend: Trend }[];
  recommendedSkills: string[];
  recommendedServices: string[];
  recommendedIndustries: string[];
  incomeOpportunities: { title: string; potential: number; effort: string }[];
};

export type LearningPlan = {
  roadmap: { id: string; title: string; status: "done" | "active" | "planned"; weeks: number; outcome: string }[];
  assessments: { skill: string; score: number; takenAt: string | null }[];
  resources: { title: string; type: string; provider: string; hours: number }[];
  progressPct: number;
};

export type Retainer = {
  id: string;
  client: string;
  monthlyValue: number;
  currency: string;
  hoursIncluded: number;
  hoursUsed: number;
  deliverables: string[];
  overageRate: number;
  overageHours: number;
  renewsAt: string;
  status: "active" | "paused" | "ending";
};

export type ReviewRequest = {
  id: string;
  status: "open" | "done" | "cancelled";
  comment: string;
  createdAt: string;
  reviewedAt: string | null;
  /** Only in the reviewer queue. */
  coverLetter?: string;
};

export type MentorState = {
  request: ReviewRequest | null;
  canRequest: boolean;
  /** The first proposal, when a review can be asked for it. */
  proposalId: string | null;
  canReview: boolean;
};

export type LaunchpadState = {
  applicationStatus: "not_started" | "in_review" | "accepted";
  /** profile | first_proposal | first_project | established */
  stage: string;
  isNew: boolean;
  /** Optional peer review of the first proposal. null in the demo adapter. */
  mentor: MentorState | null;
  learningModules: { title: string; status: string }[];
  supervisedWork: { title: string; reviewer: string; status: string }[];
  steps: { id: string; done: boolean; href: string }[];
  profileScore: number;
  /** level is an id: first_proposal | first_win | first_delivery | first_review */
  progression: { level: string; requirement: string; met: boolean }[];
  portfolioEvidence: string[];
  quickServiceTemplates: string[];
};

export type ProfileStrength = {
  score: number;
  items: { id: string; done: boolean; weight: number; href: string }[];
  nextActions: string[];
};

export type SavedSearch = {
  id: string;
  name: string;
  filters: { query?: string; skills?: string[]; minBudget?: number };
  alertMode: "instant" | "digest";
  active: boolean;
  createdAt: string;
};

export type Entitlements = {
  pro: {
    enabled: boolean;
    prices: { interval: string; amount: string; currency: string }[];
    active: boolean;
    entitlements: string[];
  };
  proposals: { unlimited: boolean; limit: number | null; used: number; remaining: number | null };
};

export type PricingStat =
  | { available: false; sample: number; minSample: number; reason: string }
  | {
      available: true;
      sample: number;
      minSample: number;
      currency: string;
      p25: string;
      p50: string;
      p75: string;
      scopeSize: string;
      skillCluster: string;
    };

export type PortfolioImportPreview = {
  kind: string;
  sourceUrl: string;
  title: string;
  description: string;
};

export type EarningsBlock = {
  currency: string;
  available: number;
  held: number;
  inTransit: number;
  paidOut: number;
  inEscrow: number;
  fees: number;
  earned: number;
};

export type EarningsSummary = {
  currencies: EarningsBlock[];
  years: { year: number; currency: string; earned: number; fees: number; gross: number; paidOut: number }[];
  taxNote: string;
};

export type PaymentLinkRow = {
  id: string;
  token: string;
  title: string;
  description: string;
  amount: string;
  currency: string;
  status: string;
  expiresAt: string | null;
};

export type AgentMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  at: string;
  actions?: AIRecommendation[];
};

export type FreelancerSettings = {
  profile: { displayName: string; headline: string; timezone: string; languages: string[] };
  rates: { hourly: number; minimumProject: number; currency: string };
  notifications: { newMatches: boolean; proposalUpdates: boolean; payments: boolean; weeklyDigest: boolean };
  privacy: { publicProfile: boolean; showEarnings: boolean; searchable: boolean };
  payouts: { method: string; schedule: string; account: string };
};

/** What the settings page may save. Payouts, time zone and languages are not sent from it. */
export type FreelancerSettingsUpdate = {
  profile?: { displayName?: string; headline?: string };
  rates?: { hourly?: number; minimumProject?: number };
  notifications?: Partial<FreelancerSettings["notifications"]>;
  privacy?: Partial<FreelancerSettings["privacy"]>;
};
