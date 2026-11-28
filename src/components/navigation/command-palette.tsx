import { useLocation, useNavigate } from "@tanstack/react-router";
import { useEffect } from "react";

import {
  CommandDialog,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from "@/components/ui/command";
import { visibleSections } from "@/features/admin/sections";
import { adminMessages } from "@/i18n/admin";
import { useI18n } from "@/i18n/provider";
import { useSession } from "@/hooks/use-session";
import { publicNav, roleNav, workspaceNav, type NavItem } from "@/navigation/nav-config";
import { usePreferencesStore } from "@/stores/preferences-store";

/** Global ⌘K palette. Routes that don't exist yet are omitted, not broken. */
export function CommandPalette() {
  const open = usePreferencesStore((s) => s.commandOpen);
  const setOpen = usePreferencesStore((s) => s.setCommandOpen);
  const navigate = useNavigate();
  const { t, locale } = useI18n();
  const { user, isAuthenticated } = useSession();
  const onAdmin = useLocation({
    select: (l) => l.pathname === "/admin" || l.pathname.startsWith("/admin/"),
  });

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.key.toLowerCase() === "k" && (event.metaKey || event.ctrlKey)) {
        event.preventDefault();
        setOpen(!open);
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, setOpen]);

  const label = (item: NavItem) => (item.labelKey ? t(item.labelKey) : (item.label ?? item.id));

  const groups = isAuthenticated && user ? (roleNav[user.role] ?? workspaceNav) : workspaceNav;
  const workspaceItems = groups.flatMap((group) =>
    group.items
      .filter((item) => item.to)
      .map((item) => ({ ...item, group: group.label, text: label(item) })),
  );

  return (
    <CommandDialog open={open} onOpenChange={setOpen}>
      <CommandInput placeholder={`${t("common.search")}…`} />
      <CommandList>
        <CommandEmpty>{t("state.empty.title")}</CommandEmpty>
        {onAdmin ? (
          <CommandGroup heading={adminMessages[locale]["admin.palette.group"]}>
            {visibleSections(user?.permissions).map((section) => (
              <CommandItem
                key={section.id}
                value={adminMessages[locale][section.labelKey]}
                onSelect={() => {
                  setOpen(false);
                  navigate({ to: section.to });
                }}
              >
                <section.icon className="size-4" aria-hidden />
                {adminMessages[locale][section.labelKey]}
              </CommandItem>
            ))}
          </CommandGroup>
        ) : null}
        <CommandGroup heading="Go to">
          {workspaceItems.map((item) => (
            <CommandItem
              key={item.id}
              value={item.text}
              onSelect={() => {
                setOpen(false);
                if (item.to) navigate({ to: item.to });
              }}
            >
              <item.icon className="size-4" aria-hidden />
              {item.text}
            </CommandItem>
          ))}
        </CommandGroup>
        <CommandGroup heading="Discover">
          {publicNav.map((item) => (
            <CommandItem
              key={item.to}
              value={item.label}
              onSelect={() => {
                setOpen(false);
                navigate({ to: item.to });
              }}
            >
              {item.label}
            </CommandItem>
          ))}
        </CommandGroup>
      </CommandList>
    </CommandDialog>
  );
}
