/** Authentication, onboarding, identity and security domain types. */
import type { Role, User } from "@/types";

export type Intent = "hire" | "freelance" | "business" | "enterprise";

export const intentToRole: Record<Intent, Role> = {
  hire: "individual_client",
  freelance: "freelancer",
  business: "business_owner",
  enterprise: "enterprise_admin",
};

export type Session = {
  user: User;
  accessToken: string;
  refreshToken: string;
  /** Server tells the client whether onboarding still has to run. */
  onboardingComplete: boolean;
  emailVerified: boolean;
};

export type EmailVerificationState =
  | "sent"
  | "verifying"
  | "verified"
  | "already_verified"
  | "expired"
  | "failed";

export type OnboardingAnswers = Record<string, string | string[] | number | boolean>;

export type OnboardingResult = {
  intent: Intent;
  completeness: number;
  nextAction: { label: string; body: string } | null;
};

export type ProfileCompleteness = {
  score: number;
  tasks: {
    id: string;
    label: string;
    body: string;
    weight: number;
    done: boolean;
    optional: boolean;
  }[];
};

export type VerificationTier = "basic" | "identity" | "professional" | "skill" | "advanced";
export type VerificationStatus = "not_started" | "pending" | "verified" | "rejected" | "needs_action";

export type VerificationItem = {
  id: VerificationTier;
  label: string;
  body: string;
  status: VerificationStatus;
  note: string | null;
  updatedAt: string;
};

export type ActiveSession = {
  id: string;
  device: string;
  browser: string;
  location: string;
  ip: string;
  lastActive: string;
  current: boolean;
};

export type LoginEvent = {
  id: string;
  at: string;
  location: string;
  device: string;
  result: "success" | "failed" | "blocked";
};

export type ConnectedAccount = {
  id: string;
  provider: "google" | "apple" | "microsoft" | "github";
  label: string;
  connected: boolean;
  email: string | null;
};

export type ApiKeyRecord = {
  id: string;
  label: string;
  masked: string;
  createdAt: string;
  lastUsed: string | null;
};

export type SecurityOverview = {
  passwordUpdatedAt: string;
  twoFactorEnabled: boolean;
  sessions: ActiveSession[];
  loginHistory: LoginEvent[];
  connectedAccounts: ConnectedAccount[];
  apiKeys: ApiKeyRecord[];
};

export type ProfileVisibility = "public" | "marketplace" | "private" | "matching_only";

export type AccountDeletionState = {
  requestedAt: string | null;
  recoveryDays: number;
  consequences: string[];
};
