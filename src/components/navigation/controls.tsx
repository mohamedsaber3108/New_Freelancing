import { Link } from "@tanstack/react-router";
import {
  Bell,
  Building,
  ChevronsUpDown,
  Languages,
  LogOut,
  Monitor,
  Moon,
  Search,
  Settings,
  ShieldCheck,
  Sun,
  UserRound,
} from "lucide-react";

import { AsyncState, InlineLoading } from "@/components/states/state-views";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { ScrollArea } from "@/components/ui/scroll-area";
import { useNotifications } from "@/hooks/use-platform-data";
import { useI18n } from "@/i18n/provider";
import { useAuthStore } from "@/stores/auth-store";
import { usePreferencesStore, type ThemeMode } from "@/stores/preferences-store";
import { cn } from "@/lib/utils";
import type { Role } from "@/types";

export function ThemeToggle() {
  const { t } = useI18n();
  const theme = usePreferencesStore((s) => s.theme);
  const setTheme = usePreferencesStore((s) => s.setTheme);
  const icons: Record<ThemeMode, typeof Sun> = { light: Sun, dark: Moon, system: Monitor };
  const Icon = icons[theme];

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" size="icon" aria-label={t("common.theme")} className="min-h-9 min-w-9">
          <Icon className="size-4" aria-hidden />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        <DropdownMenuLabel>{t("common.theme")}</DropdownMenuLabel>
        <DropdownMenuRadioGroup value={theme} onValueChange={(v) => setTheme(v as ThemeMode)}>
          <DropdownMenuRadioItem value="light">Light</DropdownMenuRadioItem>
          <DropdownMenuRadioItem value="dark">Dark</DropdownMenuRadioItem>
          <DropdownMenuRadioItem value="system">System</DropdownMenuRadioItem>
        </DropdownMenuRadioGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

export function LocaleToggle() {
  const { locale, setLocale, t } = useI18n();
  return (
    <Button
      variant="ghost"
      size="sm"
      onClick={() => setLocale(locale === "en" ? "ar" : "en")}
      aria-label={t("common.language")}
    >
      <Languages className="size-4" aria-hidden />
      {locale === "en" ? "العربية" : "English"}
    </Button>
  );
}

export function CommandTrigger() {
  const setCommandOpen = usePreferencesStore((s) => s.setCommandOpen);
  const { t } = useI18n();
  return (
    <Button
      variant="outline"
      size="sm"
      onClick={() => setCommandOpen(true)}
      className="w-full justify-between gap-6 text-muted-foreground sm:w-64"
    >
      <span className="inline-flex items-center gap-2">
        <Search className="size-4" aria-hidden />
        {t("common.search")}
      </span>
      <kbd className="rounded border border-border px-1.5 text-[10px]">⌘K</kbd>
    </Button>
  );
}

export function NotificationCenter() {
  const { t, formatDate } = useI18n();
  const query = useNotifications();
  const unread = query.data?.results.filter((n) => !n.read).length ?? 0;

  return (
    <Popover>
      <PopoverTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          className="relative min-h-9 min-w-9"
          aria-label={t("common.notifications")}
        >
          <Bell className="size-4" aria-hidden />
          {unread > 0 ? (
            <span className="absolute end-1.5 top-1.5 size-2 rounded-full bg-error" aria-hidden />
          ) : null}
        </Button>
      </PopoverTrigger>
      <PopoverContent align="end" className="w-80 p-0">
        <div className="flex items-center justify-between border-b border-border px-4 py-3">
          <p className="text-sm font-semibold">{t("common.notifications")}</p>
          <Badge variant="secondary">{unread} new</Badge>
        </div>
        <ScrollArea className="max-h-80">
          <div className="p-2">
            <AsyncState
              query={query}
              skeleton={<InlineLoading />}
              isEmpty={(data) => data.results.length === 0}
            >
              {(data) => (
                <ul className="space-y-1">
                  {data.results.map((n) => (
                    <li
                      key={n.id}
                      className={cn(
                        "rounded-lg px-3 py-2.5 text-sm",
                        n.read ? "opacity-70" : "bg-muted/50",
                      )}
                    >
                      <p className="font-medium">{n.title}</p>
                      <p className="text-xs text-muted-foreground">{n.body}</p>
                      <p className="pt-1 text-[11px] text-muted-foreground">{formatDate(n.at)}</p>
                    </li>
                  ))}
                </ul>
              )}
            </AsyncState>
          </div>
        </ScrollArea>
      </PopoverContent>
    </Popover>
  );
}

const roleLabels: Record<Role, string> = {
  guest: "Guest",
  individual_client: "Individual client",
  freelancer: "Freelancer",
  business_owner: "Business owner",
  business_member: "Business member",
  enterprise_admin: "Enterprise admin",
  platform_admin: "Platform admin",
};

export function WorkspaceSwitcher() {
  const user = useAuthStore((s) => s.user);
  const switchRole = useAuthStore((s) => s.switchRole);

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="outline" size="sm" className="justify-between gap-2">
          <span className="inline-flex items-center gap-2">
            <Building className="size-4" aria-hidden />
            {user ? roleLabels[user.role] : "Workspace"}
          </span>
          <ChevronsUpDown className="size-3.5" aria-hidden />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="start" className="w-56">
        <DropdownMenuLabel>Switch workspace / role</DropdownMenuLabel>
        <DropdownMenuSeparator />
        {(
          [
            "individual_client",
            "freelancer",
            "business_owner",
            "enterprise_admin",
          ] as Role[]
        ).map((role) => (
          <DropdownMenuItem key={role} onSelect={() => switchRole(role)}>
            {roleLabels[role]}
          </DropdownMenuItem>
        ))}
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

export function UserMenu() {
  const user = useAuthStore((s) => s.user);
  const signOut = useAuthStore((s) => s.signOut);
  const { locale, tr } = useI18n();
  const name = user ? (locale === "ar" ? user.nameAr : user.name) : tr("Guest");

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" size="icon" className="min-h-9 min-w-9" aria-label="Account menu">
          <Avatar className="size-8">
            <AvatarFallback className="bg-primary text-xs text-primary-foreground">
              {name.slice(0, 2).toUpperCase()}
            </AvatarFallback>
          </Avatar>
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-56">
        <DropdownMenuLabel className="space-y-0.5">
          <p className="text-sm font-medium">{name}</p>
          <p className="text-xs font-normal text-muted-foreground">{user?.email ?? tr("Not signed in")}</p>
        </DropdownMenuLabel>
        <DropdownMenuSeparator />
        <DropdownMenuItem asChild>
          <Link to="/workspace">
            <UserRound className="size-4" aria-hidden />
            {tr("Workspace")}
          </Link>
        </DropdownMenuItem>
        <DropdownMenuItem asChild>
          <Link to="/settings">
            <Settings className="size-4" aria-hidden />
            {tr("Settings")}
          </Link>
        </DropdownMenuItem>
        <DropdownMenuItem asChild>
          <Link to="/settings">
            <ShieldCheck className="size-4" aria-hidden />
            {tr("Security center")}
          </Link>
        </DropdownMenuItem>
        <DropdownMenuSeparator />
        <DropdownMenuItem onSelect={signOut} className="text-destructive focus:text-destructive">
          <LogOut className="size-4 rtl:-scale-x-100" aria-hidden />
          {tr("Sign out")}
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
