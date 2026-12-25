import { Link, useLocation } from "@tanstack/react-router";
import { Bell, Compass, FolderKanban, LayoutDashboard, MessageSquare } from "lucide-react";

import { useSession } from "@/hooks/use-session";
import { cn } from "@/lib/utils";
import { roleHome, type AppPath } from "@/navigation/nav-config";
import { isLinkable } from "@/navigation/visibility";
import type { Role } from "@/types";
import { useTr } from "@/i18n/provider";

type Tab = { id: string; to: AppPath; label: string; icon: typeof Compass };

const projectsFor: Partial<Record<Role, AppPath>> = {
  freelancer: "/freelancer/projects",
  individual_client: "/client/projects",
  business_owner: "/business/projects",
  business_member: "/business/projects",
  enterprise_admin: "/enterprise/assignments",
};

/** Thumb-reachable navigation for authenticated surfaces on small screens. */
export function MobileTabBar() {
  const tr = useTr();
  const pathname = useLocation({ select: (l) => l.pathname });
  const { isAuthenticated, user } = useSession();
  if (!isAuthenticated || !user) return null;

  const allTabs: Tab[] = [
    { id: "home", to: roleHome[user.role], label: "Home", icon: LayoutDashboard },
    { id: "dalel", to: "/dalel", label: "Dalel", icon: Compass },
    { id: "work", to: projectsFor[user.role] ?? "/contracts", label: "Work", icon: FolderKanban },
    { id: "messages", to: "/messages", label: "Messages", icon: MessageSquare },
    { id: "alerts", to: "/notifications", label: "Alerts", icon: Bell },
  ];
  const tabs = allTabs.filter((tab) => isLinkable(tab.to));

  return (
    <nav
      aria-label={tr("Primary")}
      className="fixed inset-x-0 bottom-0 z-40 border-t border-border bg-background/95 pb-[env(safe-area-inset-bottom)] backdrop-blur-xl lg:hidden"
    >
      <ul className="flex">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const active = pathname === tab.to || pathname.startsWith(`${tab.to}/`);
          return (
            <li key={tab.id} className="flex-1">
              <Link
                to={tab.to}
                aria-current={active ? "page" : undefined}
                className={cn(
                  "flex min-h-14 flex-col items-center justify-center gap-1 px-1 text-[11px] transition-colors",
                  active ? "text-primary" : "text-muted-foreground hover:text-foreground",
                )}
              >
                <Icon className="size-5 shrink-0" aria-hidden />
                <span className="truncate">{tr(tab.label)}</span>
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
