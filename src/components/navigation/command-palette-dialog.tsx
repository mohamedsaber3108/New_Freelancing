import { useLocation, useNavigate } from "@tanstack/react-router";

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

/** The palette dialog itself (cmdk, nav maps, admin strings). Loaded on first ⌘K by command-palette.tsx. */
export function CommandPaletteDialog() {
  const open = usePreferencesStore((s) => s.commandOpen);
  const setOpen = usePreferencesStore((s) => s.setCommandOpen);
  const navigate = useNavigate();
  const { tr, t, locale } = useI18n();
  const { user, isAuthenticated } = useSession();
  const onAdmin = useLocation({
    select: (l) => l.pathname === "/admin" || l.pathname.startsWith("/admin/"),
  });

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
        <CommandGroup heading={tr("Go to")}>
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
        <CommandGroup heading={tr("Discover")}>
          {publicNav.map((item) => (
            <CommandItem
              key={item.to}
              value={item.label}
              onSelect={() => {
                setOpen(false);
                navigate({ to: item.to });
              }}
            >
              {tr(item.label)}
            </CommandItem>
          ))}
        </CommandGroup>
      </CommandList>
    </CommandDialog>
  );
}
