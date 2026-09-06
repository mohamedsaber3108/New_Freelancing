import { Link, useLocation } from "@tanstack/react-router";
import { Bell, Briefcase, Compass, LayoutDashboard, MessageSquare } from "lucide-react";

import { useSession } from "@/hooks/use-session";
import { cn } from "@/lib/utils";
import type { AppPath } from "@/navigation/nav-config";

type Tab = { id: string; to: AppPath; label: string; icon: typeof Compass };

const tabs: Tab[] = [
  { id: "home", to: "/workspace", label: "Home", icon: LayoutDashboard },
  { id: "discover", to: "/explore", label: "Discover", icon: Compass },
  { id: "work", to: "/contracts", label: "Work", icon: Briefcase },
  { id: "messages", to: "/messages", label: "Messages", icon: MessageSquare },
  { id: "alerts", to: "/notifications", label: "Alerts", icon: Bell },
];

/** Thumb-reachable navigation for authenticated surfaces on small screens. */
export function MobileTabBar() {
  const pathname = useLocation({ select: (l) => l.pathname });
  const { isAuthenticated } = useSession();
  if (!isAuthenticated) return null;

  return (
    <nav
      aria-label="Primary"
      className="fixed inset-x-0 bottom-0 z-40 border-t border-border bg-background/95 pb-[env(safe-area-inset-bottom)] backdrop-blur-xl lg:hidden"
    >
      <ul className="grid grid-cols-5">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const active = pathname === tab.to || pathname.startsWith(`${tab.to}/`);
          return (
            <li key={tab.id}>
              <Link
                to={tab.to}
                aria-current={active ? "page" : undefined}
                className={cn(
                  "flex min-h-14 flex-col items-center justify-center gap-1 px-1 text-[11px] transition-colors",
                  active ? "text-primary" : "text-muted-foreground hover:text-foreground",
                )}
              >
                <Icon className="size-5 shrink-0" aria-hidden />
                <span className="truncate">{tab.label}</span>
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
