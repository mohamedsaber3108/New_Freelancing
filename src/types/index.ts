/** Domain types shared across the platform. */

export type ApiEnvelope<T> = {
  success: boolean;
  data: T;
  message: string;
  errors: Record<string, string[]> | null;
};

export type Paginated<T> = {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
};

export type Role =
  | "guest"
  | "individual_client"
  | "freelancer"
  | "business_owner"
  | "business_member"
  | "enterprise_admin"
  | "platform_admin";

export type Permission =
  | "project.view"
  | "project.manage"
  | "contract.sign"
  | "finance.view"
  | "finance.pay"
  | "team.manage"
  | "org.manage"
  | "talent.hire"
  | "admin.access"
  // Staff section permissions (same names as backend apps/core/permissions_catalog.py)
  | "support.manage"
  | "moderation.manage"
  | "compliance.manage"
  | "dispute.manage"
  | "audit.read"
  | "config.manage"
  | "verification.review"
  | "verification.decide"
  | "user.suspend"
  | "finance.manage"
  | "featureflag.manage"
  | "fraud.review"
  | "fraud.hold";

export type ProviderType =
  "freelancer" | "specialist" | "expert" | "consultant" | "team" | "agency" | "company";

export type EngagementType =
  | "talent_hire"
  | "service"
  | "consultation"
  | "solution"
  | "custom_project"
  | "team"
  | "managed_outcome"
  | "retainer"
  | "continuation";

export type VerificationLevel = "unverified" | "email" | "identity" | "business" | "enterprise";

export type Availability = "available" | "limited" | "booked" | "unavailable";

export type Money = { amount: number; currency: "USD" | "EGP" | "SAR" | "AED" };

export type User = {
  id: string;
  name: string;
  nameAr: string;
  email: string;
  avatarUrl: string | null;
  role: Role;
  permissions: Permission[];
  locale: "en" | "ar";
  organizationId: string | null;
};

export type Provider = {
  id: string;
  name: string;
  nameAr: string;
  headline: string;
  headlineAr: string;
  type: ProviderType;
  avatarUrl: string | null;
  location: string;
  timezone: string;
  skills: string[];
  rating: number;
  reviewCount: number;
  completedProjects: number;
  successRate: number;
  hourlyRate: Money | null;
  startingPrice: Money | null;
  availability: Availability;
  capacityPct: number;
  verification: VerificationLevel;
  matchScore: number;
  matchReasons: string[];
  engagementTypes: EngagementType[];
  outcomes: string[];
};

export type Service = {
  id: string;
  title: string;
  titleAr: string;
  summary: string;
  category: string;
  providerId: string;
  price: Money;
  deliveryDays: number;
  rating: number;
  reviewCount: number;
  engagementType: EngagementType;
  outcome: string;
};

export type Solution = {
  id: string;
  title: string;
  titleAr: string;
  problem: string;
  outcome: string;
  category: string;
  priceFrom: Money;
  durationWeeks: number;
  includedRoles: string[];
  confidence: number;
};

export type Team = {
  id: string;
  name: string;
  focus: string;
  memberAvatars: string[];
  size: number;
  rating: number;
  availability: Availability;
  startingPrice: Money;
  verification: VerificationLevel;
};

export type ProjectStatus =
  | "discovery"
  | "scoping"
  | "contracting"
  | "funding"
  | "execution"
  | "qa"
  | "review"
  | "accepted"
  | "closed";

export type HealthLevel = "healthy" | "at_risk" | "critical";

export type Milestone = {
  id: string;
  title: string;
  dueDate: string;
  status: "pending" | "in_progress" | "submitted" | "approved" | "blocked";
  amount: Money;
  progress: number;
};

export type Task = {
  id: string;
  title: string;
  assignee: string;
  status: "backlog" | "in_progress" | "review" | "done";
  priority: "low" | "medium" | "high";
  dueDate: string;
};

export type Project = {
  id: string;
  name: string;
  client: string;
  providerId: string;
  status: ProjectStatus;
  health: HealthLevel;
  progress: number;
  budget: Money;
  spent: Money;
  startDate: string;
  endDate: string;
  outcome: string;
  outcomeProgress: number;
  engagementType: EngagementType;
  milestones: Milestone[];
  tasks: Task[];
  risks: { id: string; title: string; severity: "low" | "medium" | "high"; owner: string }[];
};

export type ActivityItem = {
  id: string;
  actor: string;
  action: string;
  target: string;
  at: string;
  kind: "system" | "human" | "ai";
};

export type NotificationItem = {
  id: string;
  title: string;
  body: string;
  at: string;
  read: boolean;
  kind: "project" | "finance" | "ai" | "trust" | "message";
};

export type Review = {
  id: string;
  author: string;
  role: string;
  rating: number;
  body: string;
  at: string;
  outcomeVerified: boolean;
};

export type ProofOfWork = {
  id: string;
  title: string;
  client: string;
  metric: string;
  metricValue: string;
  verifiedBy: string;
  at: string;
};

export type AIMessageRole = "user" | "assistant" | "system";

export type AISuggestionKind = "recommendation" | "action" | "automation" | "approval_required";

export type AIMessage = {
  id: string;
  role: AIMessageRole;
  content: string;
  at: string;
};

export type AISuggestion = {
  id: string;
  kind: AISuggestionKind;
  title: string;
  detail: string;
  confidence: number;
  impact: string;
};

export type Contract = {
  id: string;
  title: string;
  parties: string[];
  value: Money;
  status: "draft" | "sent" | "signed" | "active" | "completed";
  signedAt: string | null;
  terms: string[];
};

export type ApiError = {
  status: number;
  code:
    | "unauthorized"
    | "forbidden"
    | "not_found"
    | "offline"
    | "server"
    | "validation"
    | "rate_limit"
    | "conflict"
    | "step_up_required";
  /** Seconds from the Retry-After header on a 429 lockout, when the server sent one. */
  retryAfterSeconds?: number;
  /** Server reference of the failed request, shown behind "Details" for support. */
  requestId?: string;
  /** Sentence for the user (src/services/error-messages.ts). */
  message: string;
  fieldErrors: Record<string, string[]> | null;
};
