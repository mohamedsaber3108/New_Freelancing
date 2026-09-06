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

export type AppPath = "/" | "/workspace" | "/settings";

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
      { id: "contracts", labelKey: "workspace.contracts", icon: FileSignature },
    ],
  },
  {
    id: "ops",
    label: "Operations",
    items: [
      { id: "finance", labelKey: "workspace.finance", icon: Wallet, permission: "finance.view" },
      { id: "messages", labelKey: "workspace.messages", icon: MessagesSquare },
      { id: "calendar", labelKey: "workspace.calendar", icon: Calendar },
      { id: "assistant", labelKey: "workspace.assistant", icon: Bot, badge: "AI" },
    ],
  },
  {
    id: "account",
    label: "Account",
    items: [
      { id: "trust", labelKey: "workspace.trust", icon: ShieldCheck },
      { id: "support", labelKey: "workspace.support", icon: LifeBuoy },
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
