import {
  Bot,
  Calendar,
  FileSignature,
  FolderKanban,
  LayoutDashboard,
  LifeBuoy,
  MessagesSquare,
  Settings,
  ShieldCheck,
  Users,
  Wallet,
} from "lucide-react";

import type { MessageKey } from "@/i18n/messages";
import type { Permission, Role } from "@/types";

export type PublicPath =
  | "/"
  | "/explore"
  | "/search"
  | "/saved"
  | "/talent"
  | "/services"
  | "/solutions"
  | "/teams"
  | "/experts"
  | "/consultation"
  | "/categories"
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
  | "/legal/terms"
  | "/legal/privacy"
  | "/legal/cookies"
  | "/legal/community"
  | "/legal/payments"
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
  | "/discover";

export interface NavItem {
  id: string;
  labelKey: MessageKey;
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

export const workspaceNav: NavGroup[] = [
  {
    id: "work",
    label: "Work",
    items: [
      { id: "dashboard", labelKey: "workspace.dashboard", icon: LayoutDashboard, to: "/workspace" },
      { id: "projects", labelKey: "workspace.projects", icon: FolderKanban },
      { id: "talent", labelKey: "workspace.talent", icon: Users },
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
      { id: "assistant", labelKey: "workspace.assistant", icon: Bot, badge: "AI" },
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
];

export const publicNav: { labelKey: MessageKey; to?: AppPath; hash?: string }[] = [
  { labelKey: "nav.solutions", hash: "#solutions" },
  { labelKey: "nav.talent", hash: "#talent" },
  { labelKey: "nav.services", hash: "#services" },
  { labelKey: "nav.outcomes", hash: "#outcomes" },
];

/** Role-scoped landing surface, used by protected routes after sign-in. */
export const roleHome: Record<Role, AppPath> = {
  guest: "/",
  individual_client: "/workspace",
  freelancer: "/workspace",
  business_owner: "/workspace",
  business_member: "/workspace",
  enterprise_admin: "/workspace",
  platform_admin: "/workspace",
};
