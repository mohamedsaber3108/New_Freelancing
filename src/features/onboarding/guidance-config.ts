import type { AppPath } from "@/navigation/nav-config";
import type { Role } from "@/types";

export type TourStop = {
  id: string;
  title: string;
  body: string;
  /** Where the tour takes you so the step happens on the real interface. */
  to: AppPath;
};

export type ChecklistTask = {
  id: string;
  title: string;
  body: string;
  to: AppPath;
  cta: string;
};

const baseTour: TourStop[] = [
  {
    id: "dalel",
    title: "Start with the problem, not a search box",
    body: "Dalel turns what you're trying to achieve into a scope, a price and the right people.",
    to: "/dalel",
  },
  {
    id: "explore",
    title: "Explore is the whole catalogue",
    body: "Talent, services, solutions and teams in one place, with filters that narrow by outcome.",
    to: "/explore",
  },
];

const roleTour: Record<Role, TourStop[]> = {
  guest: baseTour,
  individual_client: [
    ...baseTour,
    {
      id: "projects",
      title: "Your projects live here",
      body: "Every funded engagement gets a workspace: timeline, deliverables, approvals and payments.",
      to: "/client/projects",
    },
    {
      id: "budget",
      title: "Money is always visible",
      body: "Funding, invoices and releases sit together so nothing clears without your acceptance.",
      to: "/client/finance",
    },
  ],
  freelancer: [
    ...baseTour,
    {
      id: "opportunities",
      title: "Opportunities matched to you",
      body: "Work is routed by fit, not by who bids fastest.",
      to: "/freelancer/opportunities",
    },
    {
      id: "services",
      title: "Package what you do",
      body: "A written scope with a price sells while you sleep.",
      to: "/freelancer/services",
    },
    {
      id: "earnings",
      title: "Earnings and payouts",
      body: "Track what's pending, available and paid, with invoices generated on acceptance.",
      to: "/freelancer/earnings",
    },
  ],
  business_owner: [
    ...baseTour,
    {
      id: "workforce",
      title: "Your external workforce",
      body: "Teams, talent and vendors in one governed view.",
      to: "/business/teams",
    },
    {
      id: "procurement",
      title: "Approvals and procurement",
      body: "Budgets, sign-off and vendor records follow every engagement.",
      to: "/business/procurement",
    },
  ],
  business_member: [
    ...baseTour,
    {
      id: "projects",
      title: "Delivery in progress",
      body: "Follow the work your organisation has funded.",
      to: "/business/projects",
    },
  ],
  enterprise_admin: [
    ...baseTour,
    {
      id: "workforce",
      title: "Workforce at scale",
      body: "Pools, assignments and vendor delivery across the organisation.",
      to: "/enterprise/workforce",
    },
    {
      id: "compliance",
      title: "Governance built in",
      body: "Compliance, audit trail and spend reporting are part of the platform, not an add-on.",
      to: "/enterprise/compliance",
    },
  ],
  platform_admin: baseTour,
};

const roleChecklist: Record<Role, ChecklistTask[]> = {
  guest: [
    { id: "ask-dalel", title: "Ask Dalel your first question", body: "Describe the outcome you want.", to: "/dalel", cta: "Open Dalel" },
    { id: "explore", title: "Browse the catalogue", body: "See talent, services, solutions and teams.", to: "/explore", cta: "Explore" },
    { id: "account", title: "Create your account", body: "Save work and start a real project.", to: "/register", cta: "Sign up" },
  ],
  individual_client: [
    { id: "ask-dalel", title: "Describe your first problem", body: "Dalel scopes it and routes it.", to: "/dalel", cta: "Open Dalel" },
    { id: "shortlist", title: "Shortlist providers", body: "Compare fit, price and delivery time.", to: "/discover", cta: "Start discovery" },
    { id: "fund", title: "Fund your first project", body: "Money is held until you accept the work.", to: "/client/finance", cta: "Review budget" },
    { id: "workspace", title: "Open your project workspace", body: "Timeline, deliverables, approvals, payments.", to: "/client/projects", cta: "View projects" },
    { id: "profile", title: "Complete your profile", body: "Better context means better matches.", to: "/settings", cta: "Settings" },
  ],
  freelancer: [
    { id: "profile", title: "Complete your profile", body: "Title, skills, rate and availability.", to: "/freelancer/settings", cta: "Edit profile" },
    { id: "portfolio", title: "Add portfolio work", body: "Proof beats promises.", to: "/freelancer/portfolio", cta: "Add work" },
    { id: "service", title: "Publish your first service", body: "A packaged scope with a fixed price.", to: "/freelancer/services", cta: "Create service" },
    { id: "opportunity", title: "Respond to an opportunity", body: "Matched work is waiting.", to: "/freelancer/opportunities", cta: "See matches" },
    { id: "payout", title: "Set up payouts", body: "So earnings can actually reach you.", to: "/freelancer/earnings", cta: "Payout details" },
  ],
  business_owner: [
    { id: "company", title: "Complete company details", body: "Used on contracts and invoices.", to: "/business/settings", cta: "Company settings" },
    { id: "members", title: "Invite your team", body: "Give people the right permissions.", to: "/business/teams", cta: "Invite" },
    { id: "approvals", title: "Set approval rules", body: "Decide who signs off on spend.", to: "/business/procurement", cta: "Procurement" },
    { id: "first-request", title: "Raise your first request", body: "Dalel routes it to talent, a service or a team.", to: "/business/projects", cta: "New request" },
  ],
  business_member: [
    { id: "profile", title: "Complete your profile", body: "So teammates know your role.", to: "/settings", cta: "Settings" },
    { id: "projects", title: "Follow active delivery", body: "See what your organisation has funded.", to: "/business/projects", cta: "View projects" },
  ],
  enterprise_admin: [
    { id: "org", title: "Confirm organisation details", body: "Entities, countries and policies.", to: "/enterprise/settings", cta: "Organisation" },
    { id: "sso", title: "Prepare identity and access", body: "SSO and provisioning readiness.", to: "/enterprise/integrations", cta: "Integrations" },
    { id: "pools", title: "Create a talent pool", body: "Pre-approved capacity for your teams.", to: "/enterprise/talent-pools", cta: "Talent Cloud" },
    { id: "compliance", title: "Review compliance settings", body: "Audit trail, screening and residency.", to: "/enterprise/compliance", cta: "Compliance" },
  ],
  platform_admin: [
    { id: "workspace", title: "Open the workspace", body: "Delivery across every engagement.", to: "/workspace", cta: "Workspace" },
  ],
};

export function tourForRole(role: Role): TourStop[] {
  return roleTour[role] ?? baseTour;
}

export function checklistForRole(role: Role): ChecklistTask[] {
  return roleChecklist[role] ?? roleChecklist.guest;
}
