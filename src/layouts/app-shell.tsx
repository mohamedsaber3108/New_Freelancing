import { Link, useLocation } from "@tanstack/react-router";
import { Menu } from "lucide-react";

import { UsamLogo } from "@/components/brand/usam-logo";
import type { ReactNode } from "react";

import {
  CommandTrigger,
  LocaleToggle,
  NotificationCenter,
  ThemeToggle,
  UserMenu,
  WorkspaceSwitcher,
} from "@/components/navigation/controls";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Sheet, SheetContent, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { MobileTabBar } from "@/components/navigation/mobile-tab-bar";
import { DalelLauncher } from "@/components/dalel/dalel-launcher";
import { GuidanceDock } from "@/components/onboarding/guidance-dock";
import { PageTransition } from "@/components/motion/motion-kit";
import { useRealtimeBridge, useUnreadCounts } from "@/hooks/use-realtime";
import { useSession } from "@/hooks/use-session";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";
import { roleNav, workspaceNav } from "@/navigation/nav-config";

function SidebarNav({ onNavigate }: { onNavigate?: () => void }) {
  const { t } = useI18n();
  const { can, user, isAuthenticated } = useSession();
  const pathname = useLocation({ select: (l) => l.pathname });
  const unread = useUnreadCounts().data?.messages ?? 0;
  const groups = isAuthenticated && user ? (roleNav[user.role] ?? workspaceNav) : workspaceNav;

  return (
    <nav aria-label="Workspace" className="space-y-6 p-3">
      {groups.map((group) => (
        <div key={group.id} className="space-y-1">
          <p className="px-3 pb-1 text-[11px] font-semibold uppercase tracking-[0.1em] text-muted-foreground">
            {group.label}
          </p>
          {group.items
            .filter((item) => !item.permission || can(item.permission))
            .map((item) => {
              const Icon = item.icon;
              const active = item.to === pathname;
              const content = (
                <>
                  <Icon className="size-4 shrink-0" aria-hidden />
                  <span className="flex-1 text-start">
                    {item.labelKey ? t(item.labelKey) : (item.label ?? item.id)}
                  </span>
                  {item.to === "/messages" && unread > 0 ? (
                    <Badge className="h-5 min-w-5 justify-center px-1 text-[10px]">{unread}</Badge>
                  ) : item.badge ? (
                    <Badge variant="secondary" className="text-[10px]">
                      {item.badge}
                    </Badge>
                  ) : null}
                </>
              );
              const classes = cn(
                "flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors",
                active
                  ? "bg-primary/10 font-medium text-primary"
                  : "text-muted-foreground hover:bg-muted hover:text-foreground",
              );
              return item.to ? (
                <Link key={item.id} to={item.to} className={classes} onClick={onNavigate}>
                  {content}
                </Link>
              ) : (
                <button
                  key={item.id}
                  type="button"
                  className={cn(classes, "cursor-not-allowed opacity-60")}
                  aria-disabled
                  title="Available in a later phase"
                >
                  {content}
                </button>
              );
            })}
        </div>
      ))}
    </nav>
  );
}

/** Authenticated workspace shell used by every role-scoped surface. */
export function AppShell({
  title,
  description,
  actions,
  children,
}: {
  title: string;
  description?: string;
  actions?: ReactNode;
  children: ReactNode;
}) {
  const { t } = useI18n();
  const pathname = useLocation({ select: (l) => l.pathname });
  useRealtimeBridge(); // live messages, unread counts and notifications for every signed-in page

  return (
    <div className="flex min-h-dvh bg-muted/30">
      <a href="#workspace-content" className="skip-link">
        Skip to content
      </a>
      <aside className="sticky top-0 hidden h-screen w-64 shrink-0 border-e border-border bg-background lg:block">
        <div className="flex h-16 items-center border-b border-border px-5">
          <Link to="/" aria-label={t("brand.name")} className="focus-ring inline-flex items-center rounded-md">
            <UsamLogo className="h-7" title={t("brand.name")} />
          </Link>
        </div>
        <ScrollArea className="h-[calc(100vh-4rem)]">
          <SidebarNav />
        </ScrollArea>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 border-b border-border bg-background/85 backdrop-blur-xl">
          <div className="flex h-16 items-center gap-3 px-4 sm:px-6">
            <Sheet>
              <SheetTrigger asChild>
                <Button
                  variant="ghost"
                  size="icon"
                  aria-label="Open navigation"
                  className="min-h-11 min-w-11 lg:hidden"
                >
                  <Menu className="size-5" aria-hidden />
                </Button>
              </SheetTrigger>
              <SheetContent side="left" className="w-72 p-0">
                <SheetTitle className="px-5 py-4">
                  <Link to="/" aria-label={t("brand.name")} className="focus-ring inline-flex items-center rounded-md">
                    <UsamLogo className="h-6" title={t("brand.name")} />
                  </Link>
                </SheetTitle>
                <SidebarNav />
              </SheetContent>
            </Sheet>
            <Link
              to="/"
              aria-label={t("brand.name")}
              className="focus-ring inline-flex items-center rounded-md lg:hidden"
            >
              <UsamLogo className="h-6" title={t("brand.name")} />
            </Link>
            <div className="hidden md:block">
              <WorkspaceSwitcher />
            </div>
            <div className="flex-1" />
            <div className="hidden sm:block">
              <CommandTrigger />
            </div>
            <LocaleToggle />
            <ThemeToggle />
            <NotificationCenter />
            <UserMenu />
          </div>
        </header>

        <main
          id="workspace-content"
          tabIndex={-1}
          className="mx-auto w-full max-w-7xl flex-1 space-y-6 p-4 pb-mobile-nav sm:p-6"
        >
          <div className="grid grid-cols-[minmax(0,1fr)] items-end gap-4 sm:flex sm:flex-wrap sm:justify-between">
            <div className="min-w-0 space-y-1">
              <h1 className="text-balance text-xl font-semibold tracking-[-0.02em] sm:text-2xl">{title}</h1>
              {description ? (
                <p className="text-sm text-muted-foreground">{description}</p>
              ) : null}
            </div>
            {actions}
          </div>
          <PageTransition routeKey={pathname}>{children}</PageTransition>
        </main>
      </div>
      <DalelLauncher />
      <GuidanceDock />
      <MobileTabBar />
    </div>
  );
}
