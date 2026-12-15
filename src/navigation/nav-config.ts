import {
  Bot,
  Building2,
  Calendar,
  ClipboardCheck,
  Compass,
  FileSignature,
  FolderKanban,
  Gauge,
  Handshake,
  Layers,
  LayoutDashboard,
  LifeBuoy,
  LineChart,
  MessagesSquare,
  Plug,
  Settings,
  ShieldCheck,
  Sparkles,
  Store,
  Target,
  TrendingUp,
  UserRound,
  Users,
  Wallet,
} from "lucide-react";

import type { MessageKey } from "@/i18n/messages";
import type { Permission, Role } from "@/types";

import { filterNavGroups, isLinkable } from "./visibility";

export type PublicPath =
  | "/"
  | "/explore"
  | "/features"
  | "/search"
  | "/saved"
  | "/talent"
  | "/services"
  | "/solutions"
  | "/teams"
  | "/experts"
  | "/consultation"
  | "/categories"
  | "/dalel"
  | "/how-it-works"
  | "/for-freelancers"
  | "/for-business"
  | "/enterprise"
  | "/pricing"
  | "/case-studies"
  | "/trust"
  | "/about"
  | "/contact"
  | "/help"
  | "/blog"
  | "/legal"
  | "/legal/terms"
  | "/legal/privacy"
  | "/legal/cookies"
  | "/legal/community"
  | "/legal/payments"
  | "/legal/acceptable-use"
  | "/legal/ai-data-use"
  | "/legal/data-rights"
  | "/legal/security"
  | "/legal/subprocessors"
  | "/legal/international-transfers"
  | "/legal/payments-refunds"
  | "/legal/payment-security"
  | "/legal/provider-terms"
  | "/legal/business-terms"
  | "/legal/candidate-privacy"
  | "/status";

export type AppPath =
  | PublicPath
  | "/workspace"
  | "/settings"
  | "/messages"
  | "/notifications"
  | "/calendar"
  | "/documents"
  | "/data-room"
  | "/finance"
  | "/contracts"
  | "/reviews"
  | "/trust-center"
  | "/support"
  | "/login"
  | "/register"
  | "/session-expired"
  | "/discover"
  /* freelancer */
  | "/freelancer"
  | "/freelancer/opportunities"
  | "/freelancer/projects"
  | "/freelancer/services"
  | "/freelancer/clients"
  | "/freelancer/portfolio"
  | "/freelancer/earnings"
  | "/freelancer/growth"
  | "/freelancer/settings"
  /* client */
  | "/client"
  | "/client/discover"
  | "/client/talent"
  | "/client/services"
  | "/client/solutions"
  | "/client/projects"
  | "/client/finance"
  | "/client/settings"
  /* business */
  | "/business"
  | "/business/talent"
  | "/business/teams"
  | "/business/solutions"
  | "/business/projects"
  | "/business/vendors"
  | "/business/procurement"
  | "/business/analytics"
  | "/business/settings"
  /* enterprise */
  | "/enterprise/workforce"
  | "/enterprise/talent-pools"
  | "/enterprise/assignments"
  | "/enterprise/vendors"
  | "/enterprise/procurement"
  | "/enterprise/compliance"
  | "/enterprise/analytics"
  | "/enterprise/integrations"
  | "/enterprise/settings";

export interface NavItem {
  id: string;
  labelKey?: MessageKey;
  label?: string;
  icon: typeof LayoutDashboard;
  /** Routes that don't exist yet stay disabled instead of breaking navigation. */
  to?: AppPath;
  permission?: Permission;
  badge?: string;
}

export interface NavGroup {
  id: string;
  label: string;
  items: NavItem[];
}

const shared = (home: AppPath): NavGroup => ({
  id: "shared",
  label: "Platform",
  items: [
    { id: "dalel", label: "Dalel", icon: Compass, to: "/dalel" },
    { id: "messages", label: "Messages", icon: MessagesSquare, to: "/messages" },
    { id: "notifications", label: "Notifications", icon: Sparkles, to: "/notifications" },
    { id: "saved", label: "Saved", icon: Layers, to: "/saved" },
    { id: "support", label: "Support", icon: LifeBuoy, to: "/support" },
    { id: "settings", label: "Settings", icon: Settings, to: home === "/freelancer" ? "/freelancer/settings" : "/settings" },
  ],
});

const freelancerNav: NavGroup[] = [
  {
    id: "business",
    label: "My business",
    items: [
      { id: "dashboard", label: "Dashboard", icon: LayoutDashboard, to: "/freelancer" },
      { id: "opportunities", label: "Opportunities", icon: Target, to: "/freelancer/opportunities" },
      { id: "projects", label: "Projects", icon: FolderKanban, to: "/freelancer/projects" },
      { id: "clients", label: "Clients", icon: Handshake, to: "/freelancer/clients" },
    ],
  },
  {
    id: "offer",
    label: "What I offer",
    items: [
      { id: "services", label: "Services", icon: Store, to: "/freelancer/services" },
      { id: "portfolio", label: "Portfolio", icon: Layers, to: "/freelancer/portfolio" },
      { id: "earnings", label: "Earnings", icon: Wallet, to: "/freelancer/earnings" },
      { id: "growth", label: "Growth", icon: TrendingUp, to: "/freelancer/growth" },
    ],
  },
  shared("/freelancer"),
];

const clientNav: NavGroup[] = [
  {
    id: "work",
    label: "Get work done",
    items: [
      { id: "dashboard", label: "Dashboard", icon: LayoutDashboard, to: "/client" },
      { id: "discover", label: "Discover", icon: Compass, to: "/client/discover" },
      { id: "projects", label: "Projects", icon: FolderKanban, to: "/client/projects" },
      { id: "finance", label: "Budget", icon: Wallet, to: "/client/finance" },
    ],
  },
  {
    id: "sources",
    label: "Ways to solve it",
    items: [
      { id: "talent", label: "Talent", icon: Users, to: "/client/talent" },
      { id: "services", label: "Services", icon: Store, to: "/client/services" },
      { id: "solutions", label: "Solutions", icon: Target, to: "/client/solutions" },
    ],
  },
  shared("/client"),
];

const businessNav: NavGroup[] = [
  {
    id: "org",
    label: "Organisation",
    items: [
      { id: "dashboard", label: "Dashboard", icon: LayoutDashboard, to: "/business" },
      { id: "workforce", label: "Workforce", icon: Users, to: "/business/teams" },
      { id: "talent", label: "Talent", icon: UserRound, to: "/business/talent" },
      { id: "projects", label: "Projects", icon: FolderKanban, to: "/business/projects" },
    ],
  },
  {
    id: "ops",
    label: "Operations",
    items: [
      { id: "solutions", label: "Solutions", icon: Target, to: "/business/solutions" },
      { id: "vendors", label: "Vendors", icon: Building2, to: "/business/vendors" },
      { id: "procurement", label: "Procurement", icon: ClipboardCheck, to: "/business/procurement" },
      { id: "analytics", label: "Analytics", icon: LineChart, to: "/business/analytics" },
    ],
  },
  shared("/business"),
];

const enterpriseNav: NavGroup[] = [
  {
    id: "workforce",
    label: "Workforce",
    items: [
      { id: "dashboard", label: "Dashboard", icon: LayoutDashboard, to: "/enterprise" },
      { id: "pools", label: "Talent Cloud", icon: Layers, to: "/enterprise/talent-pools" },
      { id: "workforce", label: "Workforce", icon: Users, to: "/enterprise/workforce" },
      { id: "assignments", label: "Assignments", icon: Gauge, to: "/enterprise/assignments" },
    ],
  },
  {
    id: "governance",
    label: "Governance",
    items: [
      { id: "vendors", label: "Vendors", icon: Building2, to: "/enterprise/vendors" },
      { id: "procurement", label: "Procurement", icon: ClipboardCheck, to: "/enterprise/procurement" },
      { id: "compliance", label: "Compliance", icon: ShieldCheck, to: "/enterprise/compliance" },
      { id: "analytics", label: "Analytics", icon: LineChart, to: "/enterprise/analytics" },
      { id: "integrations", label: "Integrations", icon: Plug, to: "/enterprise/integrations" },
    ],
  },
  shared("/enterprise" as AppPath),
];

/** Legacy generic workspace nav, used when a role has no dedicated OS. */
export const workspaceNav: NavGroup[] = filterNavGroups([
  {
    id: "work",
    label: "Work",
    items: [
      { id: "dashboard", labelKey: "workspace.dashboard", icon: LayoutDashboard, to: "/workspace" },
      { id: "projects", labelKey: "workspace.projects", icon: FolderKanban, to: "/client/projects" },
      { id: "talent", labelKey: "workspace.talent", icon: Users, to: "/talent" },
      { id: "contracts", labelKey: "workspace.contracts", icon: FileSignature, to: "/contracts" },
    ],
  },
  {
    id: "ops",
    label: "Operations",
    items: [
      { id: "finance", labelKey: "workspace.finance", icon: Wallet, permission: "finance.view", to: "/finance" },
      { id: "messages", labelKey: "workspace.messages", icon: MessagesSquare, to: "/messages" },
      { id: "calendar", labelKey: "workspace.calendar", icon: Calendar, to: "/calendar" },
      { id: "assistant", labelKey: "workspace.assistant", icon: Bot, badge: "AI", to: "/dalel" },
    ],
  },
  {
    id: "account",
    label: "Account",
    items: [
      { id: "trust", labelKey: "workspace.trust", icon: ShieldCheck, to: "/trust-center" },
      { id: "support", labelKey: "workspace.support", icon: LifeBuoy, to: "/support" },
      { id: "settings", labelKey: "workspace.settings", icon: Settings, to: "/settings" },
    ],
  },
] as NavGroup[]);

/** Role-aware navigation: the signed-in experience adapts to who you are. */
export const roleNav: Record<Role, NavGroup[]> = {
  guest: workspaceNav,
  individual_client: filterNavGroups(clientNav),
  freelancer: filterNavGroups(freelancerNav),
  business_owner: filterNavGroups(businessNav),
  business_member: filterNavGroups(businessNav),
  enterprise_admin: filterNavGroups(enterpriseNav),
  platform_admin: filterNavGroups(enterpriseNav),
};

/** Public navigation — discovery only. Never authenticated-only surfaces. */
export const publicNav: { label: string; to: AppPath }[] = [
  { label: "Explore", to: "/explore" },
  { label: "Solutions", to: "/solutions" },
  { label: "Talent", to: "/talent" },
  { label: "Services", to: "/services" },
  { label: "How It Works", to: "/how-it-works" },
  { label: "For Business", to: "/for-business" },
].filter((i) => isLinkable(i.to)) as { label: string; to: AppPath }[];

/** Role-scoped landing surface, used by protected routes after sign-in. */
export const roleHome: Record<Role, AppPath> = {
  guest: "/",
  individual_client: "/client",
  freelancer: "/freelancer",
  business_owner: "/business",
  business_member: "/business",
  enterprise_admin: "/enterprise",
  platform_admin: "/workspace",
};
