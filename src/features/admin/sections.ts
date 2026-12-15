import {
  BadgeCheck,
  Building2,
  Cpu,
  FileText,
  Gavel,
  LineChart,
  LayoutDashboard,
  ScrollText,
  ShieldCheck,
  Sparkles,
  Users,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";

import type { AdminMessageKey } from "@/i18n/admin";
import type { Permission } from "@/types";

export type AdminSectionId =
  | "overview"
  | "users"
  | "organizations"
  | "verification"
  | "briefs"
  | "contracts"
  | "disputes"
  | "audit"
  | "engines"
  | "growth"
  | "ai";

export type AdminSection = {
  id: AdminSectionId;
  to:
    | "/admin"
    | "/admin/users"
    | "/admin/organizations"
    | "/admin/verification"
    | "/admin/briefs"
    | "/admin/contracts"
    | "/admin/disputes"
    | "/admin/audit"
    | "/admin/engines"
    | "/admin/growth"
    | "/admin/ai";
  labelKey: AdminMessageKey;
  icon: LucideIcon;
  /** Needed to see the section. Same names the staff API checks (apps/staffapi/views.py). */
  permission: Permission;
  /** Staff API list path, when the section has one. */
  api?: string;
};

export const ADMIN_SECTIONS: readonly AdminSection[] = [
  {
    id: "overview",
    to: "/admin",
    labelKey: "admin.nav.overview",
    icon: LayoutDashboard,
    permission: "admin.access",
  },
  {
    id: "users",
    to: "/admin/users",
    labelKey: "admin.nav.users",
    icon: Users,
    permission: "support.manage",
    api: "/staff/users",
  },
  {
    id: "organizations",
    to: "/admin/organizations",
    labelKey: "admin.nav.organizations",
    icon: Building2,
    permission: "support.manage",
    api: "/staff/organizations",
  },
  {
    id: "verification",
    to: "/admin/verification",
    labelKey: "admin.nav.verification",
    icon: BadgeCheck,
    permission: "verification.review",
    api: "/staff/verifications",
  },
  {
    id: "briefs",
    to: "/admin/briefs",
    labelKey: "admin.nav.briefs",
    icon: FileText,
    permission: "moderation.manage",
    api: "/staff/briefs",
  },
  {
    id: "contracts",
    to: "/admin/contracts",
    labelKey: "admin.nav.contracts",
    icon: ShieldCheck,
    permission: "compliance.manage",
    api: "/staff/contracts",
  },
  {
    id: "disputes",
    to: "/admin/disputes",
    labelKey: "admin.nav.disputes",
    icon: Gavel,
    permission: "dispute.manage",
    api: "/staff/disputes",
  },
  {
    id: "audit",
    to: "/admin/audit",
    labelKey: "admin.nav.audit",
    icon: ScrollText,
    permission: "audit.read",
    api: "/staff/audit",
  },
  {
    id: "engines",
    to: "/admin/engines",
    labelKey: "admin.nav.engines",
    icon: Cpu,
    permission: "config.manage",
    api: "/staff/engines",
  },
  {
    id: "growth",
    to: "/admin/growth",
    labelKey: "admin.nav.growth",
    icon: LineChart,
    permission: "config.manage",
    api: "/staff/growth/lifecycle-rules",
  },
  {
    id: "ai",
    to: "/admin/ai",
    labelKey: "admin.nav.ai",
    icon: Sparkles,
    permission: "config.manage",
    api: "/staff/ai/overview",
  },
];

/** Sections this permission list may see. Every staff section also needs `admin.access`. */
export function visibleSections(permissions: readonly Permission[] | undefined): AdminSection[] {
  const held = new Set(permissions ?? []);
  if (!held.has("admin.access")) return [];
  return ADMIN_SECTIONS.filter((section) => held.has(section.permission));
}
