/**
 * Mock auth/onboarding/identity/security responses.
 * Deterministic triggers let every UI state be demoed without a backend.
 */
import type { ApiError, Role, User } from "@/types";
import type {
  AccountDeletionState,
  ActiveSession,
  EmailVerificationState,
  Intent,
  OnboardingResult,
  ProfileCompleteness,
  ProfileVisibility,
  SecurityOverview,
  Session,
  VerificationItem,
} from "@/types/auth";
import { intentToRole } from "@/types/auth";

import { mockUsers } from "./mock-data";

function error(
  code: ApiError["code"],
  message: string,
  status: number,
  fieldErrors: Record<string, string[]> | null = null,
): ApiError {
  return { status, code, message, fieldErrors };
}

const permissionsByRole: Record<Role, User["permissions"]> = {
  guest: [],
  individual_client: ["project.view", "talent.hire", "contract.sign", "finance.pay"],
  freelancer: ["project.view", "contract.sign", "finance.view"],
  business_member: ["project.view", "talent.hire"],
  business_owner: [
    "project.view",
    "project.manage",
    "contract.sign",
    "finance.view",
    "finance.pay",
    "team.manage",
    "talent.hire",
  ],
  enterprise_admin: [
    "project.view",
    "project.manage",
    "contract.sign",
    "finance.view",
    "finance.pay",
    "team.manage",
    "org.manage",
    "talent.hire",
  ],
  platform_admin: ["admin.access", "project.view", "org.manage"],
};

function sessionFor(
  email: string,
  role: Role,
  name: string,
  overrides: Partial<Session> = {},
): Session {
  const base = mockUsers[0]!;
  return {
    user: {
      ...base,
      id: `u_${email.split("@")[0]}`,
      name,
      nameAr: name,
      email,
      role,
      permissions: permissionsByRole[role],
    },
    accessToken: "mock.access.token",
    refreshToken: "mock.refresh.token",
    onboardingComplete: false,
    emailVerified: true,
    ...overrides,
  };
}

/** Email prefixes drive the demo states: locked@, rate@, unverified@, new@. */
export function mockLogin(body: { email?: string; password?: string }): Session {
  const email = (body.email ?? "").trim().toLowerCase();
  if (!email) throw error("validation", "Please fix the highlighted fields", 400, { email: ["Email is required"] });
  if (email.startsWith("rate@")) {
    throw error("rate_limit", "Too many attempts. Try again in 5 minutes.", 429);
  }
  if (body.password === "wrongpass" || email.startsWith("wrong@")) {
    throw error("unauthorized", "Email or password is incorrect.", 401);
  }
  const role: Role = email.startsWith("free")
    ? "freelancer"
    : email.startsWith("ent")
      ? "enterprise_admin"
      : email.startsWith("biz")
        ? "business_owner"
        : "individual_client";
  return sessionFor(email, role, "Layla Hassan", {
    onboardingComplete: !email.startsWith("new@"),
    emailVerified: !email.startsWith("unverified@"),
  });
}

export function mockRegister(body: Record<string, unknown>): Session {
  const email = String(body["email"] ?? "").trim().toLowerCase();
  if (email.endsWith("@example.com")) {
    throw error("conflict", "An account already uses this email.", 409, {
      email: ["An account already uses this email."],
    });
  }
  const intent = (body["intent"] as Intent) ?? "hire";
  const name = `${String(body["firstName"] ?? "").trim()} ${String(body["lastName"] ?? "").trim()}`.trim();
  return sessionFor(email, intentToRole[intent], name || "New member", {
    onboardingComplete: false,
    emailVerified: false,
  });
}

export function mockGoogle(body: { intent?: Intent }): Session {
  return sessionFor("google.user@gmail.com", intentToRole[body.intent ?? "hire"], "Google user", {
    onboardingComplete: false,
    emailVerified: true,
  });
}

export function mockForgotPassword(body: { email?: string }): { email: string } {
  const email = (body.email ?? "").trim().toLowerCase();
  if (email.startsWith("rate@")) {
    throw error("rate_limit", "Too many reset requests. Try again later.", 429);
  }
  return { email };
}

export function mockResetPassword(body: { token?: string; password?: string }): { email: string } {
  if (body.token === "expired") {
    throw error("validation", "This reset link has expired. Request a new one.", 400);
  }
  return { email: "you@company.com" };
}

/** Token values map directly to the states the UI must render. */
export function mockVerifyEmail(body: { token?: string }): { state: EmailVerificationState } {
  const token = body.token ?? "";
  if (!token) return { state: "sent" };
  if (token === "expired") return { state: "expired" };
  if (token === "already") return { state: "already_verified" };
  if (token === "failed") throw error("validation", "Verification failed. Request a new link.", 400);
  return { state: "verified" };
}

export function mockOnboarding(body: { intent?: Intent }): OnboardingResult {
  const intent = body.intent ?? "hire";
  return {
    intent,
    completeness: 62,
    nextAction:
      intent === "freelance"
        ? { label: "Publish your first service", body: "Packaged work gets matched 3x more often." }
        : { label: "Describe your first problem", body: "Discovery turns it into a scoped plan." },
  };
}

export const mockCompleteness: ProfileCompleteness = {
  score: 62,
  tasks: [
    { id: "basics", label: "Account basics", body: "Name, email and language.", weight: 20, done: true, optional: false },
    { id: "intent", label: "What you're here to do", body: "Sets your workspace and matching.", weight: 15, done: true, optional: false },
    { id: "profile", label: "Profile details", body: "Headline, industries and location.", weight: 20, done: true, optional: false },
    { id: "verification", label: "Verify your identity", body: "Unlocks funded contracts.", weight: 20, done: false, optional: false },
    { id: "payment", label: "Add a payment method", body: "Needed before funding a contract.", weight: 15, done: false, optional: false },
    { id: "portfolio", label: "Add proof of work", body: "Optional, but it raises match quality.", weight: 10, done: false, optional: true },
  ],
};

export const mockVerifications: VerificationItem[] = [
  { id: "basic", label: "Basic", body: "Email and phone confirmed.", status: "verified", note: null, updatedAt: "2026-08-02T09:00:00.000Z" },
  { id: "identity", label: "Identity", body: "Government ID and liveness check.", status: "pending", note: "Usually reviewed within 24 hours.", updatedAt: "2026-09-04T11:20:00.000Z" },
  { id: "professional", label: "Professional", body: "Company registration or employment proof.", status: "needs_action", note: "Upload a clearer copy of your registration document.", updatedAt: "2026-09-01T08:10:00.000Z" },
  { id: "skill", label: "Skill", body: "Assessed work sample reviewed by a senior peer.", status: "rejected", note: "Sample did not include the source repository.", updatedAt: "2026-08-21T15:40:00.000Z" },
  { id: "advanced", label: "Advanced", body: "Background and compliance screening for enterprise work.", status: "not_started", note: null, updatedAt: "2026-08-01T10:00:00.000Z" },
];

const sessions: ActiveSession[] = [
  { id: "s_1", device: "MacBook Pro", browser: "Chrome 141", location: "Cairo, Egypt", ip: "156.201.·.·", lastActive: "Active now", current: true },
  { id: "s_2", device: "iPhone 16", browser: "Safari", location: "Cairo, Egypt", ip: "41.44.·.·", lastActive: "2 hours ago", current: false },
  { id: "s_3", device: "Windows desktop", browser: "Edge 141", location: "Riyadh, Saudi Arabia", ip: "95.19.·.·", lastActive: "Yesterday", current: false },
];

export const mockSecurity: SecurityOverview = {
  passwordUpdatedAt: "2026-06-14T12:00:00.000Z",
  twoFactorEnabled: false,
  sessions,
  loginHistory: [
    { id: "l_1", at: "2026-09-06T08:12:00.000Z", location: "Cairo, Egypt", device: "Chrome on macOS", result: "success" },
    { id: "l_2", at: "2026-09-05T19:40:00.000Z", location: "Cairo, Egypt", device: "Safari on iOS", result: "success" },
    { id: "l_3", at: "2026-09-04T02:05:00.000Z", location: "Unknown", device: "Chrome on Windows", result: "blocked" },
    { id: "l_4", at: "2026-09-03T17:31:00.000Z", location: "Cairo, Egypt", device: "Chrome on macOS", result: "failed" },
  ],
  connectedAccounts: [
    { id: "c_google", provider: "google", label: "Google", connected: true, email: "layla@northwind.co" },
    { id: "c_apple", provider: "apple", label: "Apple", connected: false, email: null },
    { id: "c_microsoft", provider: "microsoft", label: "Microsoft", connected: false, email: null },
  ],
  apiKeys: [
    { id: "k_1", label: "Reporting export", masked: "ovr_live_••••4f21", createdAt: "2026-07-02T10:00:00.000Z", lastUsed: "2026-09-05T06:00:00.000Z" },
  ],
};

export function mockChangePassword(body: { currentPassword?: string }): { updatedAt: string } {
  if (body.currentPassword === "wrongpass") {
    throw error("validation", "Current password is incorrect.", 400, {
      currentPassword: ["Current password is incorrect."],
    });
  }
  return { updatedAt: new Date().toISOString() };
}

export let mockVisibility: ProfileVisibility = "marketplace";
export function setMockVisibility(v: ProfileVisibility) {
  mockVisibility = v;
}

export const mockDeletion: AccountDeletionState = {
  requestedAt: null,
  recoveryDays: 30,
  consequences: [
    "Active contracts must be closed or transferred before deletion completes.",
    "Proof-of-work records stay attached to the contracts they belong to, without your name.",
    "Reputation, reviews and verification levels are permanently lost.",
    "Escrowed funds are released to their contractual owner during the recovery window.",
  ],
};
